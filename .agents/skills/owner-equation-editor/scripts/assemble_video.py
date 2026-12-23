"""Assemble final 1080p 30fps MP4 with blurred pillarboxes, motion cards, ASS captions, ducked music, SFX, and -14 LUFS master."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from _common import (
    ensure_cmd,
    find_broll_file,
    find_music,
    find_sfx,
    json_dump,
    json_load,
    load_brand,
    probe_media,
    resolve_episode,
    run_cmd,
)

JSON_BLOCK_RE = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.DOTALL)


def render_broll_segment(
    src: Path,
    out_mp4: Path,
    src_start: float,
    duration: float,
    aspect_mode: str,
    brand: dict[str, Any],
) -> None:
    vid = brand["video"]
    w, h, fps = int(vid["width"]), int(vid["height"]), int(vid["fps"])
    bg_hex = brand["palette"]["bg"]
    bp = vid.get("blur_pillarbox", {})
    boxblur = bp.get("boxblur", "28:2")
    brightness = bp.get("brightness", -0.18)
    saturation = bp.get("saturation", 0.75)
    trans = vid.get("transition", {})
    t_dur = float(trans.get("duration_sec", 0.25))
    half_t = min(0.18, max(0.0, t_dur / 2.0))
    # Smooth zero-drift dissolve dip through brand charcoal at cut boundaries.
    fade_f = ""
    if half_t > 0.01 and duration > half_t * 3:
        fade_f = f",fade=t=in:st=0:d={half_t:.3f}:color={bg_hex},fade=t=out:st={duration - half_t:.3f}:d={half_t:.3f}:color={bg_hex}"

    if aspect_mode == "blur_pillarbox":
        fc = (
            f"[0:v]fps={fps},split=2[bg][fg];"
            f"[bg]scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},boxblur={boxblur},"
            f"eq=brightness={brightness}:saturation={saturation}[bgb];"
            f"[fg]scale={w}:{h}:force_original_aspect_ratio=decrease[fgs];"
            f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2,setsar=1{fade_f},format=yuv420p[v]"
        )
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-ss",
                f"{src_start:.3f}",
                "-t",
                f"{duration:.3f}",
                "-i",
                str(src),
                "-filter_complex",
                fc,
                "-map",
                "[v]",
                "-an",
                "-c:v",
                vid.get("codec", "libx264"),
                "-preset",
                vid.get("preset", "medium"),
                "-crf",
                str(vid.get("crf", 18)),
                "-r",
                str(fps),
                "-t",
                f"{duration:.3f}",
                str(out_mp4),
            ]
        )
    else:
        vf = (
            f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color={bg_hex},setsar=1{fade_f},format=yuv420p"
        )
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-ss",
                f"{src_start:.3f}",
                "-t",
                f"{duration:.3f}",
                "-i",
                str(src),
                "-vf",
                vf,
                "-an",
                "-c:v",
                vid.get("codec", "libx264"),
                "-preset",
                vid.get("preset", "medium"),
                "-crf",
                str(vid.get("crf", 18)),
                "-r",
                str(fps),
                "-t",
                f"{duration:.3f}",
                str(out_mp4),
            ]
        )


def render_still_segment(
    src: Path,
    out_mp4: Path,
    duration: float,
    aspect_mode: str,
    motion: str,
    brand: dict[str, Any],
) -> None:
    vid = brand["video"]
    w, h, fps = int(vid["width"]), int(vid["height"]), int(vid["fps"])
    frames = max(1, int(round(duration * fps)))
    bg_hex = brand["palette"]["bg"]
    bp = vid.get("blur_pillarbox", {})
    boxblur = bp.get("boxblur", "28:2")
    brightness = bp.get("brightness", -0.18)
    saturation = bp.get("saturation", 0.75)

    # First normalize image to 1920x1080 (with blur_pillarbox if needed), then apply smooth zoompan.
    if aspect_mode == "blur_pillarbox":
        base_fc = (
            f"[0:v]split=2[bg][fg];"
            f"[bg]scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},boxblur={boxblur},"
            f"eq=brightness={brightness}:saturation={saturation}[bgb];"
            f"[fg]scale={w}:{h}:force_original_aspect_ratio=decrease[fgs];"
            f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2,setsar=1[base]"
        )
    else:
        base_fc = (
            f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color={bg_hex},setsar=1[base]"
        )

    trans = vid.get("transition", {})
    t_dur = float(trans.get("duration_sec", 0.25))
    slide_px = int(trans.get("slide_offset_px", 28))
    half_t = min(0.18, max(0.0, t_dur / 2.0))

    # 2x supersample prevents integer pixel stepping jitter during subtle Ken Burns motion.
    if motion == "zoom_in":
        zp = (
            f"scale={w * 2}:{h * 2},"
            f"zoompan=z='min(zoom+0.0005,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames}:s={w}x{h}:fps={fps}"
        )
    elif motion == "zoom_out":
        zp = (
            f"scale={w * 2}:{h * 2},"
            f"zoompan=z='if(lte(on,1),1.06,max(1.0,zoom-0.0005))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames}:s={w}x{h}:fps={fps}"
        )
    elif motion == "pan_up":
        zp = (
            f"scale={w * 2}:{h * 2},"
            f"zoompan=z='1.05':x='iw/2-(iw/zoom/2)':y='max(0,(ih-ih/zoom)*(1-on/{max(1, frames)}))':"
            f"d={frames}:s={w}x{h}:fps={fps}"
        )
    else:
        zp = f"loop=loop={frames - 1}:size=1:start=0,fps={fps}"

    # Smooth SaaS slide-in + dissolve settle over the opening 0.25s (zero cumulative timeline drift).
    if trans.get("style") == "dissolve_slide" and t_dur > 0.05 and duration > t_dur * 2:
        slide_fc = (
            f"color=c={bg_hex}:s={w}x{h}:r={fps}:d={duration:.3f}[bg_s];"
            f"[base]{zp},fade=t=in:st=0:d={half_t:.3f}:color={bg_hex},"
            f"fade=t=out:st={duration - half_t:.3f}:d={half_t:.3f}:color={bg_hex}[fg_s];"
            f"[bg_s][fg_s]overlay=x='if(lt(t,{t_dur:.3f}),{slide_px}*pow(1-t/{t_dur:.3f},2),0)':y=0,"
            f"format=yuv420p[v]"
        )
        fc = f"{base_fc};{slide_fc}"
    else:
        fade_f = ""
        if half_t > 0.01 and duration > half_t * 3:
            fade_f = f",fade=t=in:st=0:d={half_t:.3f}:color={bg_hex},fade=t=out:st={duration - half_t:.3f}:d={half_t:.3f}:color={bg_hex}"
        fc = f"{base_fc};[base]{zp}{fade_f},format=yuv420p[v]"
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(src),
            "-filter_complex",
            fc,
            "-map",
            "[v]",
            "-an",
            "-c:v",
            vid.get("codec", "libx264"),
            "-preset",
            vid.get("preset", "medium"),
            "-crf",
            str(vid.get("crf", 18)),
            "-r",
            str(fps),
            "-t",
            f"{duration:.3f}",
            str(out_mp4),
        ]
    )


def build_audio_master(
    ep_dir: Path,
    work_dir: Path,
    sb: dict[str, Any],
    total_dur: float,
    brand: dict[str, Any],
) -> tuple[Path, list[str], str | None, list[dict[str, Any]]]:
    audio_cfg = brand["audio"]
    sr = int(audio_cfg.get("sample_rate", 48000))
    ch = int(audio_cfg.get("channels", 2))
    target_i = float(audio_cfg.get("target_lufs", -14.0))
    target_tp = float(audio_cfg.get("target_true_peak_db", -1.0))
    target_lra = float(audio_cfg.get("target_lra", 11.0))
    duck = audio_cfg.get("ducking", {})

    clean_vo = work_dir / "voiceover_clean.wav"
    warnings: list[str] = []

    music_spec = (sb.get("music") or {}).get("track") if isinstance(sb.get("music"), dict) else None
    music_vol_db = (
        float(sb["music"].get("volume_db", audio_cfg.get("music_default_volume_db", -18.0)))
        if isinstance(sb.get("music"), dict)
        else float(audio_cfg.get("music_default_volume_db", -18.0))
    )
    music_path = find_music(ep_dir, music_spec)
    if not music_path:
        warnings.append("No background music track found in inputs/music/ or assets/music/ — rendered voiceover-only.")

    sfx_events: list[dict[str, Any]] = []
    for seg in sb.get("segments", []):
        sfx = seg.get("sfx")
        if not isinstance(sfx, dict) or not sfx.get("cue"):
            continue
        cue = str(sfx["cue"])
        resolved = find_sfx(ep_dir, cue)
        if not resolved:
            warnings.append(f"SFX cue '{cue}' (segment {seg['id']}) not found — skipped softly.")
            continue
        offset = max(0.0, float(seg["start"]) + float(sfx.get("offset_sec", 0.0)))
        vol_db = float(sfx.get("volume_db", audio_cfg.get("sfx_default_volume_db", -10.0)))
        sfx_events.append({"cue": cue, "path": resolved, "delay_ms": int(round(offset * 1000)), "volume_db": vol_db})

    mixed_wav = work_dir / "audio_mixed.wav"
    inputs: list[str] = ["-i", str(clean_vo)]
    next_input_idx = 1
    filter_parts: list[str] = [
        f"[0:a]aresample={sr},aformat=channel_layouts=stereo[vo_raw]",
    ]
    mix_labels: list[str] = []

    if music_path:
        filter_parts.append("[vo_raw]asplit=2[vo_main][vo_sc]")
        mix_labels.append("[vo_main]")
        m_idx = next_input_idx
        next_input_idx += 1
        inputs.extend(["-stream_loop", "-1", "-t", f"{total_dur:.3f}", "-i", str(music_path)])
        fade_out_start = max(0.0, total_dur - 2.5)
        filter_parts.append(
            f"[{m_idx}:a]aresample={sr},aformat=channel_layouts=stereo,"
            f"volume={music_vol_db}dB,"
            f"afade=t=in:st=0:d=1.5,afade=t=out:st={fade_out_start:.3f}:d=2.5[mus_pre]"
        )
        filter_parts.append(
            f"[mus_pre][vo_sc]sidechaincompress="
            f"threshold={duck.get('threshold', 0.025)}:"
            f"ratio={duck.get('ratio', 8)}:"
            f"attack={duck.get('attack_ms', 25)}:"
            f"release={duck.get('release_ms', 380)}[mus_duck]"
        )
        mix_labels.append("[mus_duck]")
    else:
        mix_labels.append("[vo_raw]")

    for idx, ev in enumerate(sfx_events):
        s_idx = next_input_idx
        next_input_idx += 1
        inputs.extend(["-i", str(ev["path"])])
        lbl = f"[sfx_{idx}]"
        delay = ev["delay_ms"]
        filter_parts.append(
            f"[{s_idx}:a]aresample={sr},aformat=channel_layouts=stereo,"
            f"volume={ev['volume_db']}dB,adelay={delay}|{delay}{lbl}"
        )
        mix_labels.append(lbl)

    if len(mix_labels) == 1:
        filter_parts.append(f"{mix_labels[0]}anull[aout]")
    else:
        # normalize=0 keeps full voiceover level without 1/N attenuation.
        filter_parts.append(
            f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[aout]"
        )

    run_cmd(
        [
            "ffmpeg",
            "-y",
            *inputs,
            "-filter_complex",
            ";".join(filter_parts),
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

    # Two-pass loudnorm to hit YouTube -14.0 LUFS, -1.0 dBTP accurately.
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
    match = JSON_BLOCK_RE.search(pass1.stderr or "")
    master_wav = work_dir / "audio_master.wav"
    if match:
        m = json.loads(match.group(0))
        if m.get("input_i") in (None, "-inf", "inf"):
            warnings.append("Audio appears silent (-inf LUFS); skipped two-pass linear loudnorm.")
            ln_filter = f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}"
        else:
            ln_filter = (
                f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:"
                f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
                f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
                f"offset={m['target_offset']}:linear=true"
            )
    else:
        warnings.append("Could not parse loudnorm pass-1 JSON; used single-pass loudnorm fallback.")
        ln_filter = f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}"

    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(mixed_wav),
            "-af",
            ln_filter,
            "-ar",
            str(sr),
            "-ac",
            str(ch),
            "-c:a",
            "pcm_s16le",
            str(master_wav),
        ]
    )
    sfx_report = [{"cue": e["cue"], "file": e["path"].name, "delay_ms": e["delay_ms"]} for e in sfx_events]
    return master_wav, warnings, (str(music_path) if music_path else None), sfx_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble final 1080p 30fps YouTube MP4 via FFmpeg.")
    parser.add_argument("--episode", required=True, help="Episode path or slug.")
    args = parser.parse_args()

    if not ensure_cmd("ffmpeg") or not ensure_cmd("ffprobe"):
        raise RuntimeError("ffmpeg and ffprobe are required on PATH.")

    ep_dir = resolve_episode(args.episode)
    work_dir = ep_dir / "work"
    out_dir = ep_dir / "outputs"
    seg_dir = work_dir / "segments"
    seg_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    sb = json_load(work_dir / "storyboard.json")
    brand = load_brand()
    vid = brand["video"]
    audio_cfg = brand["audio"]
    clean_vo = work_dir / "voiceover_clean.wav"
    total_dur = probe_media(clean_vo)["duration"]

    concat_lines: list[str] = []
    for idx, seg in enumerate(sb.get("segments", []), start=1):
        sid = seg["id"]
        dur = float(seg["end"]) - float(seg["start"])
        stype = seg["type"]
        am = seg.get("aspect_mode", "native")
        motion = seg.get("motion", "zoom_in" if stype in ("card", "image") else "none")
        seg_mp4 = seg_dir / f"{idx:03d}_{sid}.mp4"

        print(f"[{idx}/{len(sb['segments'])}] Rendering {sid} ({stype}, {dur:.2f}s, {am}, {motion})")
        if stype == "card":
            card_png = work_dir / "cards" / f"{sid}.png"
            if not card_png.is_file():
                raise FileNotFoundError(f"Missing rendered card PNG: {card_png}. Run render_cards.py first.")
            render_still_segment(card_png, seg_mp4, dur, "native", motion, brand)
        elif stype == "image":
            src = find_broll_file(ep_dir, seg["source"])
            if not src:
                raise FileNotFoundError(f"Missing image source: {seg['source']}")
            render_still_segment(src, seg_mp4, dur, am, motion, brand)
        elif stype == "broll":
            src = find_broll_file(ep_dir, seg["source"])
            if not src:
                raise FileNotFoundError(f"Missing broll source: {seg['source']}")
            render_broll_segment(src, seg_mp4, float(seg.get("source_start", 0.0)), dur, am, brand)
        else:
            raise ValueError(f"Unknown segment type: {stype}")

        # Relative POSIX path inside concat.txt avoids Windows escaping quirks.
        concat_lines.append(f"file 'segments/{seg_mp4.name}'")

    concat_txt = work_dir / "concat.txt"
    concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

    video_captioned = work_dir / "video_captioned.mp4"
    captions_ass = work_dir / "captions.ass"
    vf_args = ["-vf", "ass=captions.ass"] if captions_ass.is_file() else []
    print("Concatenating segments and burning in ASS captions...")
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            "concat.txt",
            *vf_args,
            "-c:v",
            vid.get("codec", "libx264"),
            "-preset",
            vid.get("preset", "medium"),
            "-crf",
            str(vid.get("crf", 18)),
            "-pix_fmt",
            vid.get("pix_fmt", "yuv420p"),
            "-r",
            str(vid.get("fps", 30)),
            "-an",
            video_captioned.name,
        ],
        cwd=work_dir,
    )

    print("Mixing voiceover + ducked music + SFX and normalizing to -14 LUFS...")
    master_wav, warnings, music_used, sfx_report = build_audio_master(ep_dir, work_dir, sb, total_dur, brand)

    final_mp4 = out_dir / "final.mp4"
    print(f"Muxing final MP4 -> {final_mp4}")
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_captioned),
            "-i",
            str(master_wav),
            "-c:v",
            "copy",
            "-c:a",
            audio_cfg.get("codec", "aac"),
            "-b:a",
            audio_cfg.get("bitrate", "192k"),
            "-ar",
            str(audio_cfg.get("sample_rate", 48000)),
            "-ac",
            str(audio_cfg.get("channels", 2)),
            "-movflags",
            "+faststart",
            "-shortest",
            str(final_mp4),
        ]
    )

    report = {
        "final_mp4": str(final_mp4),
        "music_used": music_used,
        "sfx_used": sfx_report,
        "captions_burned": captions_ass.is_file(),
        "warnings": warnings,
    }
    json_dump(work_dir / "assembly_report.json", report)
    for w in warnings:
        print(f"[WARN] {w}")
    print(f"Assembly complete: {final_mp4}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
