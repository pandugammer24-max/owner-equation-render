"""Clean raw voiceover audio (dead-air/breath trim) BEFORE timestamp alignment."""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import (
    ensure_cmd,
    find_voiceover,
    json_dump,
    load_brand,
    probe_media,
    resolve_episode,
    run_cmd,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean raw voiceover into work/voiceover_clean.wav.")
    parser.add_argument("--episode", required=True, help="Episode path or slug.")
    parser.add_argument(
        "--input",
        default=None,
        help="Optional explicit audio file path (e.g. work/voiceover_tts.mp3 from Edge-TTS).",
    )
    parser.add_argument(
        "--skip-trim",
        action="store_true",
        help="Skip silence removal (convert to 48kHz mono WAV only, e.g. to preserve TTS/SRT timing).",
    )
    args = parser.parse_args()

    if not ensure_cmd("ffmpeg") or not ensure_cmd("ffprobe"):
        raise RuntimeError("ffmpeg and ffprobe are required on PATH.")

    ep_dir = resolve_episode(args.episode)
    inputs_dir = ep_dir / "inputs"
    work_dir = ep_dir / "work"
    work_dir.mkdir(parents=True, exist_ok=True)

    raw_vo = Path(args.input).resolve() if args.input else find_voiceover(inputs_dir)
    if not raw_vo or not raw_vo.is_file():
        raise FileNotFoundError(f"No voiceover audio found ({args.input or inputs_dir})")

    brand = load_brand()
    audio_cfg = brand["audio"]
    sr = int(audio_cfg.get("sample_rate", 48000))
    trim_cfg = audio_cfg.get("silence_trim", {})
    hp_hz = int(trim_cfg.get("highpass_hz", 80))
    thresh_db = float(trim_cfg.get("threshold_db", -38))
    min_sil = float(trim_cfg.get("min_silence_sec", 0.55))
    keep_pad = float(trim_cfg.get("keep_pad_sec", 0.18))

    out_wav = work_dir / "voiceover_clean.wav"
    if args.skip_trim:
        af = f"highpass=f={hp_hz}"
    else:
        # Uses FFmpeg 6/7 `stop_silence` (NOT legacy `leave_silence`).
        af = (
            f"highpass=f={hp_hz},"
            f"silenceremove="
            f"start_periods=1:start_duration=0.1:start_threshold={thresh_db}dB:start_silence=0.05:"
            f"stop_periods=-1:stop_duration={min_sil}:stop_threshold={thresh_db}dB:stop_silence={keep_pad}"
        )

    raw_info = probe_media(raw_vo)
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_vo),
            "-af",
            af,
            "-ar",
            str(sr),
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ]
    )
    clean_info = probe_media(out_wav)
    removed = max(0.0, raw_info["duration"] - clean_info["duration"])

    report = {
        "raw_file": str(raw_vo),
        "clean_file": str(out_wav),
        "skip_trim": bool(args.skip_trim),
        "sample_rate": sr,
        "raw_duration_sec": round(raw_info["duration"], 3),
        "clean_duration_sec": round(clean_info["duration"], 3),
        "removed_sec": round(removed, 3),
        "filter": af,
    }
    json_dump(work_dir / "audio_prep_report.json", report)

    print(
        f"Voiceover prepared: {out_wav.name} | "
        f"raw={report['raw_duration_sec']}s -> clean={report['clean_duration_sec']}s "
        f"(removed {report['removed_sec']}s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
