"""Mix clean voiceover + auto-ducked ambient/custom music + two-pass -14 LUFS master."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from _common import (
    ensure_cmd,
    find_music,
    json_dump,
    json_load,
    load_brand,
    probe_media,
    resolve_episode,
    run_cmd,
)
from generate_ambient_music import generate_ambient_wav

JSON_BLOCK_RE = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.DOTALL)


def main() -> int:
    parser = argparse.ArgumentParser(description="Create mastered stereo -14 LUFS audio track.")
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()

    if not ensure_cmd("ffmpeg") or not ensure_cmd("ffprobe"):
        raise RuntimeError("ffmpeg and ffprobe required on PATH.")

    ep_dir = resolve_episode(args.episode)
    work_dir = ep_dir / "work"
    brand = load_brand()
    audio_cfg = brand["audio"]
    sr = int(audio_cfg.get("sample_rate", 48000))
    ch = int(audio_cfg.get("channels", 2))
    target_i = float(audio_cfg.get("target_lufs", -14.0))
    target_tp = float(audio_cfg.get("target_true_peak_db", -1.0))
    target_lra = float(audio_cfg.get("target_lra", 11.0))
    duck = audio_cfg.get("ducking", {})

    clean_vo = work_dir / "voiceover_clean.wav"
    total_dur = probe_media(clean_vo)["duration"]
    sb = json_load(work_dir / "storyboard.json")
    music_spec = (sb.get("music") or {}).get("track") if isinstance(sb.get("music"), dict) else None
    music_path = find_music(ep_dir, music_spec)
    music_vol_db = -14.0

    if not music_path:
        # Synthesize warm lush dark-ambient cinematic bed so no video is ever dead silent.
        music_path = work_dir / "ambient_bed.wav"
        generate_ambient_wav(music_path, total_dur + 1.0)
        music_vol_db = -13.5
        print(f"No custom music found — generated dark-ambient bed: {music_path.name}")
    else:
        music_vol_db = float(audio_cfg.get("music_default_volume_db", -17.0))
        print(f"Using custom music track: {music_path}")

    fade_out_start = max(0.0, total_dur - 3.0)
    mixed_wav = work_dir / "audio_mixed.wav"
    fc = (
        f"[0:a]aresample={sr},aformat=channel_layouts=stereo,asplit=2[vo_main][vo_sc];"
        f"[1:a]aresample={sr},aformat=channel_layouts=stereo,"
        f"volume={music_vol_db}dB,"
        f"afade=t=in:st=0:d=2.0,afade=t=out:st={fade_out_start:.3f}:d=3.0[mus_pre];"
        f"[mus_pre][vo_sc]sidechaincompress="
        f"threshold={duck.get('threshold', 0.02)}:"
        f"ratio={duck.get('ratio', 6)}:"
        f"attack={duck.get('attack_ms', 35)}:"
        f"release={duck.get('release_ms', 450)}[mus_duck];"
        f"[vo_main][mus_duck]amix=inputs=2:duration=first:normalize=0[aout]"
    )
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(clean_vo),
            "-stream_loop",
            "-1",
            "-t",
            f"{total_dur:.3f}",
            "-i",
            str(music_path),
            "-filter_complex",
            fc,
            "-map",
            "[aout]",
            "-ar",
            str(sr),
            "-ac",
            str(ch),
            "-c:a",
            "pcm_s16le",
            str(mixed_wav),
        ]
    )

    # Two-pass loudnorm to -14.0 LUFS, -1.0 dBTP
    pass1 = run_cmd(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(mixed_wav),
            "-af",
            f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json",
            "-f",
            "null",
            "-",
        ]
    )
    m = JSON_BLOCK_RE.search(pass1.stderr or "")
    master_wav = work_dir / "audio_master.wav"
    if m:
        stats = json.loads(m.group(0))
        if stats.get("input_i") in (None, "-inf", "inf"):
            ln = f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}"
        else:
            ln = (
                f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:"
                f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
                f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
                f"offset={stats['target_offset']}:linear=true"
            )
    else:
        ln = f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}"

    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(mixed_wav),
            "-af",
            ln,
            "-ar",
            str(sr),
            "-ac",
            str(ch),
            "-c:a",
            "pcm_s16le",
            str(master_wav),
        ]
    )
    json_dump(
        work_dir / "assembly_report.json",
        {
            "music_used": str(music_path),
            "warnings": [],
            "engine": "remotion_v2",
        },
    )
    print(f"Mastered audio ready: {master_wav} (music: {music_path.name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
