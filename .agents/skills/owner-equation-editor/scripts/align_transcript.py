"""Generate word-level timestamps & burned-in ASS captions aligned to work/voiceover_clean.wav."""

from __future__ import annotations

import argparse
import importlib.util
import re
from pathlib import Path
from typing import Any

from _common import (
    find_supplied_transcript,
    format_ass_time,
    format_srt_time,
    json_dump,
    json_load,
    load_brand,
    probe_media,
    resolve_episode,
)

SRT_TIME_RE = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})"
)


def parse_srt_time(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def parse_srt(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
    blocks = re.split(r"\n\s*\n", text.strip())
    segments: list[dict[str, Any]] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        ts_idx = next((i for i, ln in enumerate(lines) if SRT_TIME_RE.search(ln)), -1)
        if ts_idx < 0:
            continue
        m = SRT_TIME_RE.search(lines[ts_idx])
        if not m:
            continue
        start = parse_srt_time(*m.groups()[:4])
        end = parse_srt_time(*m.groups()[4:])
        body = " ".join(lines[ts_idx + 1 :]).strip()
        if not body:
            continue
        words_raw = body.split()
        span = max(0.05, end - start)
        step = span / max(1, len(words_raw))
        words = [
            {
                "word": w,
                "start": round(start + i * step, 3),
                "end": round(start + (i + 1) * step, 3),
            }
            for i, w in enumerate(words_raw)
        ]
        segments.append(
            {
                "start": round(start, 3),
                "end": round(end, 3),
                "text": body,
                "words": words,
                "timing_source": "supplied_srt_interpolated",
            }
        )
    return segments


def transcribe_faster_whisper(audio_path: Path, cfg: dict[str, Any], language: str) -> list[dict[str, Any]]:
    from faster_whisper import WhisperModel

    model_name = cfg.get("model", "small.en")
    device = cfg.get("device", "cpu")
    compute_type = cfg.get("compute_type", "int8")
    model = WhisperModel(model_name, device=device, compute_type=compute_type)
    seg_iter, _ = model.transcribe(
        str(audio_path),
        language=language,
        word_timestamps=True,
        vad_filter=False,
    )
    out: list[dict[str, Any]] = []
    for seg in seg_iter:
        words = []
        if seg.words:
            for w in seg.words:
                token = (w.word or "").strip()
                if not token:
                    continue
                words.append(
                    {
                        "word": token,
                        "start": round(float(w.start), 3),
                        "end": round(float(w.end), 3),
                    }
                )
        text = (seg.text or "").strip()
        if not text:
            continue
        out.append(
            {
                "start": round(float(seg.start), 3),
                "end": round(float(seg.end), 3),
                "text": text,
                "words": words,
                "timing_source": "faster_whisper",
            }
        )
    return out


def transcribe_openai_whisper(audio_path: Path, cfg: dict[str, Any], language: str) -> list[dict[str, Any]]:
    import whisper

    model_name = cfg.get("model", "small.en")
    model = whisper.load_model(model_name)
    res = model.transcribe(str(audio_path), language=language, word_timestamps=True)
    out: list[dict[str, Any]] = []
    for seg in res.get("segments", []):
        words = []
        for w in seg.get("words", []) or []:
            token = (w.get("word") or "").strip()
            if not token:
                continue
            words.append(
                {
                    "word": token,
                    "start": round(float(w["start"]), 3),
                    "end": round(float(w["end"]), 3),
                }
            )
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        out.append(
            {
                "start": round(float(seg["start"]), 3),
                "end": round(float(seg["end"]), 3),
                "text": text,
                "words": words,
                "timing_source": "openai_whisper",
            }
        )
    return out


def escape_ass_text(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def ass_color_override(ass_aabbggrr: str) -> str:
    # Convert "&H00BBGGRR" -> "&HBBGGRR&" for inline \c override tags.
    clean = ass_aabbggrr.upper().replace("&H", "").strip()
    if len(clean) == 8:
        clean = clean[2:]
    return f"&H{clean}&"


def group_words_into_cues(
    segments: list[dict[str, Any]],
    max_words: int,
    max_chars_per_line: int,
) -> list[list[dict[str, Any]]]:
    all_words: list[dict[str, Any]] = []
    for seg in segments:
        words = seg.get("words") or []
        if words:
            all_words.extend(words)
        else:
            toks = seg.get("text", "").split()
            span = max(0.05, float(seg["end"]) - float(seg["start"]))
            step = span / max(1, len(toks))
            for i, t in enumerate(toks):
                all_words.append(
                    {
                        "word": t,
                        "start": round(float(seg["start"]) + i * step, 3),
                        "end": round(float(seg["start"]) + (i + 1) * step, 3),
                    }
                )

    cues: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    max_total_chars = max_chars_per_line * 2
    for w in all_words:
        if cur:
            gap = float(w["start"]) - float(cur[-1]["end"])
            prev_word = cur[-1]["word"]
            cur_len = sum(len(x["word"]) + 1 for x in cur) + len(w["word"])
            if (
                len(cur) >= max_words
                or cur_len > max_total_chars
                or gap > 0.35
                or prev_word.endswith((".", "?", "!"))
            ):
                cues.append(cur)
                cur = []
        cur.append(w)
    if cur:
        cues.append(cur)
    return cues


def wrap_cue_two_lines(words: list[str], max_chars_per_line: int) -> tuple[list[str], int | None]:
    """Return words list and optional break index (insert \\N BEFORE break_idx)."""
    full = " ".join(words)
    if len(full) <= max_chars_per_line or len(words) < 2:
        return words, None
    # Split near middle to balance both lines visually.
    mid = len(full) / 2
    best_idx = 1
    best_dist = float("inf")
    acc = 0
    for i in range(1, len(words)):
        acc += len(words[i - 1]) + (1 if i > 1 else 0)
        dist = abs(acc - mid)
        if dist < best_dist:
            best_dist = dist
            best_idx = i
    return words, best_idx


def write_srt(cues: list[list[dict[str, Any]]], path: Path) -> None:
    lines: list[str] = []
    for idx, cue in enumerate(cues, start=1):
        start = float(cue[0]["start"])
        end = max(start + 0.15, float(cue[-1]["end"]))
        text = " ".join(w["word"] for w in cue)
        lines.append(f"{idx}\n{format_srt_time(start)} --> {format_srt_time(end)}\n{text}\n")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_ass(cues: list[list[dict[str, Any]]], brand: dict[str, Any], path: Path) -> None:
    vid = brand["video"]
    cap = brand["captions"]
    fonts = brand["fonts"]
    bold_flag = -1 if cap.get("bold", True) else 0
    header = (
        "[Script Info]\n"
        f"Title: {brand.get('brand_name', 'The Owner Equation')}\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {vid['width']}\n"
        f"PlayResY: {vid['height']}\n"
        "WrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{fonts.get('ass_font_name', 'Segoe UI')},{cap['font_size']},"
        f"{cap['primary_color_ass']},{cap['accent_color_ass']},{cap['outline_color_ass']},{cap['back_color_ass']},"
        f"{bold_flag},0,0,0,100,100,0,0,{cap['border_style']},{cap['outline']},{cap['shadow']},"
        f"{cap['alignment']},{cap['margin_l']},{cap['margin_r']},{cap['margin_v']},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events: list[str] = []
    max_chars = int(cap.get("max_chars_per_line", 36))
    highlight = bool(cap.get("highlight_active_word", True))
    accent_tag = ass_color_override(cap["accent_color_ass"])
    primary_tag = ass_color_override(cap["primary_color_ass"])

    for cue in cues:
        cue_start = float(cue[0]["start"])
        cue_end = max(cue_start + 0.15, float(cue[-1]["end"]))
        word_texts = [escape_ass_text(w["word"]) for w in cue]
        _, break_idx = wrap_cue_two_lines([w["word"] for w in cue], max_chars)

        if not highlight:
            parts = []
            for i, wt in enumerate(word_texts):
                if break_idx is not None and i == break_idx:
                    parts.append(r"\N" + wt)
                else:
                    parts.append((" " if i > 0 else "") + wt)
            events.append(
                f"Dialogue: 0,{format_ass_time(cue_start)},{format_ass_time(cue_end)},Default,,0,0,0,,{''.join(parts)}"
            )
            continue

        for active_i, w in enumerate(cue):
            ev_start = float(w["start"]) if active_i > 0 else cue_start
            if active_i + 1 < len(cue):
                ev_end = max(ev_start + 0.04, float(cue[active_i + 1]["start"]))
            else:
                ev_end = max(ev_start + 0.08, cue_end)
            parts = []
            for i, wt in enumerate(word_texts):
                prefix = r"\N" if (break_idx is not None and i == break_idx) else (" " if i > 0 else "")
                if i == active_i:
                    parts.append(f"{prefix}{{\\c{accent_tag}}}{wt}{{\\c{primary_tag}}}")
                else:
                    parts.append(f"{prefix}{wt}")
            events.append(
                f"Dialogue: 0,{format_ass_time(ev_start)},{format_ass_time(ev_end)},Default,,0,0,0,,{''.join(parts)}"
            )

    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Align transcript/captions to work/voiceover_clean.wav.")
    parser.add_argument("--episode", required=True, help="Episode path or slug.")
    parser.add_argument("--force-whisper", action="store_true", help="Ignore supplied SRT/JSON timing and run local Whisper.")
    parser.add_argument("--whisper-model", default=None, help="Override Whisper model name (e.g. small.en, medium.en).")
    args = parser.parse_args()

    ep_dir = resolve_episode(args.episode)
    inputs_dir = ep_dir / "inputs"
    work_dir = ep_dir / "work"
    clean_vo = work_dir / "voiceover_clean.wav"
    if not clean_vo.is_file():
        raise FileNotFoundError(f"Missing {clean_vo}. Run prepare_audio.py first.")

    brand = load_brand()
    clean_dur = probe_media(clean_vo)["duration"]
    drift_tol = float(brand.get("qa", {}).get("srt_drift_tol_sec", 0.5))
    language = brand.get("language", "en")
    whisper_cfg = dict(brand.get("whisper", {}))
    if args.whisper_model:
        whisper_cfg["model"] = args.whisper_model

    warnings: list[str] = []
    source_used = ""
    segments: list[dict[str, Any]] | None = None

    tts_tr = work_dir / "tts_transcript.json"
    if not args.force_whisper and tts_tr.is_file():
        loaded = json_load(tts_tr)
        cand = loaded.get("segments") if isinstance(loaded, dict) else None
        if cand:
            max_end = max(float(s["end"]) for s in cand)
            drift = abs(max_end - clean_dur)
            if drift <= max(drift_tol, 1.0):
                segments = cand
                source_used = f"edge_tts:{loaded.get('voice', 'default')}"
                print(f"Using exact Edge-TTS word boundaries (drift {drift:.2f}s).")
            else:
                msg = (
                    f"DRIFT_WARNING: tts_transcript.json ends at {max_end:.2f}s vs cleaned VO {clean_dur:.2f}s. "
                    "Falling back to Whisper."
                )
                print(msg)
                warnings.append(msg)

    supplied = None if (args.force_whisper or segments is not None) else find_supplied_transcript(inputs_dir)
    if supplied:
        try:
            if supplied.suffix.lower() == ".srt":
                cand = parse_srt(supplied)
            else:
                loaded = json_load(supplied)
                cand = loaded.get("segments", loaded) if isinstance(loaded, dict) else loaded
            if cand:
                max_end = max(float(s["end"]) for s in cand)
                drift = abs(max_end - clean_dur)
                if drift <= drift_tol:
                    segments = cand
                    source_used = f"supplied:{supplied.name}"
                    print(f"Using supplied transcript '{supplied.name}' (drift {drift:.2f}s <= {drift_tol:.2f}s).")
                else:
                    msg = (
                        f"DRIFT_WARNING: Supplied '{supplied.name}' ends at {max_end:.2f}s "
                        f"vs cleaned VO {clean_dur:.2f}s (drift {drift:.2f}s > {drift_tol:.2f}s). "
                        "Re-aligning locally on voiceover_clean.wav."
                    )
                    print(msg)
                    warnings.append(msg)
        except Exception as exc:
            msg = f"Failed to parse supplied transcript '{supplied.name}': {exc}. Falling back to local Whisper."
            print(msg)
            warnings.append(msg)

    if segments is None:
        fw_ok = importlib.util.find_spec("faster_whisper") is not None
        ow_ok = importlib.util.find_spec("whisper") is not None
        if fw_ok:
            print(f"Running faster-whisper ({whisper_cfg.get('model', 'small.en')}) on {clean_vo.name}...")
            segments = transcribe_faster_whisper(clean_vo, whisper_cfg, language)
            source_used = f"faster_whisper:{whisper_cfg.get('model', 'small.en')}"
        elif ow_ok:
            print(f"Running openai-whisper ({whisper_cfg.get('model', 'small.en')}) on {clean_vo.name}...")
            segments = transcribe_openai_whisper(clean_vo, whisper_cfg, language)
            source_used = f"openai_whisper:{whisper_cfg.get('model', 'small.en')}"
        else:
            raise RuntimeError(
                "No usable supplied transcript matched cleaned VO, and neither 'faster-whisper' "
                "nor 'openai-whisper' is installed. Install faster-whisper (pip install faster-whisper) "
                "or re-run prepare_audio.py --skip-trim with an accurately timed captions.srt."
            )

    cap_cfg = brand["captions"]
    cues = group_words_into_cues(
        segments,
        max_words=int(cap_cfg.get("max_words_per_cue", 6)),
        max_chars_per_line=int(cap_cfg.get("max_chars_per_line", 36)),
    )

    transcript_data = {
        "audio_file": str(clean_vo),
        "duration_sec": round(clean_dur, 3),
        "source": source_used,
        "warnings": warnings,
        "segments": segments,
    }
    json_dump(work_dir / "transcript.json", transcript_data)
    write_srt(cues, work_dir / "transcript.srt")
    write_ass(cues, brand, work_dir / "captions.ass")

    print(
        f"Alignment complete ({source_used}): {len(segments)} segments, {len(cues)} caption cues -> "
        "work/transcript.json, work/transcript.srt, work/captions.ass"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
