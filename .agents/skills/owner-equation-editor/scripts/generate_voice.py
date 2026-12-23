"""Generate English neural voiceover + exact word-level timestamps on GitHub Actions via Edge-TTS."""

from __future__ import annotations

import argparse
import asyncio
import inspect
import re
from pathlib import Path
from typing import Any

from _common import json_dump, load_brand, resolve_episode

TICKS_PER_SEC = 10_000_000.0
STAGE_DIR_RE = re.compile(r"\[(?:b-?roll|visual|card|sfx|music|cut|note|on[- ]?screen)[^\]]*\]", re.IGNORECASE)
MD_HEADER_RE = re.compile(r"^\s{0,3}#{1,6}\s+.*$", re.MULTILINE)
MD_BULLET_RE = re.compile(r"^\s*[-*]\s+", re.MULTILINE)


def find_script(inputs_dir: Path) -> Path | None:
    for name in ("script.txt", "script.md"):
        p = inputs_dir / name
        if p.is_file():
            return p
    return None


def clean_script_for_tts(raw_text: str) -> str:
    """Strip markdown headings/formatting and [VISUAL/B-ROLL] stage notes, keeping spoken prose."""
    text = raw_text.replace("\r\n", "\n")
    text = MD_HEADER_RE.sub("", text)
    text = STAGE_DIR_RE.sub("", text)
    # Strip markdown bold/italic/code wrappers
    text = re.sub(r"[*_`]+", "", text)
    text = MD_BULLET_RE.sub("", text)
    # Collapse excess blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def group_words_into_segments(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    segments: list[dict[str, Any]] = []
    cur: list[dict[str, Any]] = []
    for w in words:
        if cur:
            gap = float(w["start"]) - float(cur[-1]["end"])
            prev_tok = cur[-1]["word"]
            if gap > 0.65 or prev_tok.endswith((".", "?", "!")) and len(cur) >= 6:
                segments.append(
                    {
                        "start": cur[0]["start"],
                        "end": cur[-1]["end"],
                        "text": " ".join(x["word"] for x in cur),
                        "words": cur,
                        "timing_source": "edge_tts_word_boundary",
                    }
                )
                cur = []
        cur.append(w)
    if cur:
        segments.append(
            {
                "start": cur[0]["start"],
                "end": cur[-1]["end"],
                "text": " ".join(x["word"] for x in cur),
                "words": cur,
                "timing_source": "edge_tts_word_boundary",
            }
        )
    return segments


async def synthesize(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    out_mp3: Path,
) -> list[dict[str, Any]]:
    import edge_tts

    kwargs: dict[str, Any] = {"text": text, "voice": voice, "rate": rate, "pitch": pitch}
    sig = inspect.signature(edge_tts.Communicate.__init__)
    if "boundary" in sig.parameters:
        kwargs["boundary"] = "WordBoundary"

    comm = edge_tts.Communicate(**kwargs)
    words: list[dict[str, Any]] = []
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with out_mp3.open("wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                token = str(chunk.get("text", "")).strip()
                if not token:
                    continue
                start = float(chunk.get("offset", 0)) / TICKS_PER_SEC
                dur = float(chunk.get("duration", 0)) / TICKS_PER_SEC
                words.append(
                    {
                        "word": token,
                        "start": round(start, 3),
                        "end": round(start + max(0.03, dur), 3),
                    }
                )
    return words


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate voiceover via Edge-TTS from inputs/script.{txt,md}.")
    parser.add_argument("--episode", required=True, help="Episode path or slug.")
    parser.add_argument("--voice", default=None, help="Edge-TTS voice name (overrides brand.json).")
    parser.add_argument("--rate", default=None, help="Speaking rate (e.g., '+0%', '+4%').")
    parser.add_argument("--pitch", default=None, help="Voice pitch (e.g., '+0Hz', '-2Hz').")
    args = parser.parse_args()

    ep_dir = resolve_episode(args.episode)
    inputs_dir = ep_dir / "inputs"
    work_dir = ep_dir / "work"
    work_dir.mkdir(parents=True, exist_ok=True)

    script_path = find_script(inputs_dir)
    if not script_path:
        raise FileNotFoundError(f"No script.txt or script.md found in {inputs_dir}")

    raw_text = script_path.read_text(encoding="utf-8-sig")
    spoken_text = clean_script_for_tts(raw_text)
    if not spoken_text:
        raise ValueError(f"Script {script_path.name} has no spoken text after stripping headers/stage cues.")

    brand = load_brand()
    tts_cfg = brand.get("tts", {})
    voice = args.voice or tts_cfg.get("voice", "en-US-ChristopherNeural")
    rate = str(args.rate if args.rate is not None else tts_cfg.get("rate", "+0%")).strip()
    if rate and not rate.endswith("%"):
        try:
            rate = f"{int(rate):+d}%"
        except ValueError:
            rate = "+0%"
    pitch = str(args.pitch if args.pitch is not None else tts_cfg.get("pitch", "+0Hz")).strip()
    if pitch and not pitch.lower().endswith("hz"):
        try:
            pitch = f"{int(pitch):+d}Hz"
        except ValueError:
            pitch = "+0Hz"

    out_mp3 = work_dir / "voiceover_tts.mp3"
    (work_dir / "script_spoken.txt").write_text(spoken_text, encoding="utf-8")
    print(f"Synthesizing {len(spoken_text.split())} words with Edge-TTS ({voice}, rate={rate}, pitch={pitch})...")

    words = asyncio.run(synthesize(spoken_text, voice, rate, pitch, out_mp3))
    segments = group_words_into_segments(words)
    dur_est = words[-1]["end"] if words else 0.0

    json_dump(
        work_dir / "tts_transcript.json",
        {
            "engine": "edge-tts",
            "voice": voice,
            "rate": rate,
            "pitch": pitch,
            "word_count": len(words),
            "duration_est_sec": round(dur_est, 3),
            "segments": segments,
        },
    )
    print(f"TTS complete: {out_mp3.name} ({len(words)} words, ~{dur_est:.1f}s) + work/tts_transcript.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
