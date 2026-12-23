"""Automated QA checks + spot-check frame extraction for outputs/final.mp4."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from PIL import Image

from _common import ensure_cmd, json_dump, json_load, load_brand, probe_media, resolve_episode, run_cmd

LOUDNORM_JSON_RE = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.DOTALL)
BLACK_RE = re.compile(r"black_duration:([0-9.]+)")
FREEZE_RE = re.compile(r"freeze_duration:\s*([0-9.]+)")


def extract_spot_frames(final_mp4: Path, out_dir: Path, duration: float, count: int = 5) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []
    if duration <= 0:
        return saved
    for i in range(count):
        frac = 0.08 + (0.84 * i / max(1, count - 1))
        t = duration * frac
        dest = out_dir / f"frame_{i + 1:02d}_{int(round(t))}s.jpg"
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-ss",
                f"{t:.3f}",
                "-i",
                str(final_mp4),
                "-frames:v",
                "1",
                "-q:v",
                "3",
                str(dest),
            ]
        )
        saved.append(str(dest.name))
    return saved


def main() -> int:
    parser = argparse.ArgumentParser(description="Run QA checks on outputs/final.mp4 and extract spot-check frames.")
    parser.add_argument("--episode", required=True, help="Episode path or slug.")
    args = parser.parse_args()

    if not ensure_cmd("ffmpeg") or not ensure_cmd("ffprobe"):
        raise RuntimeError("ffmpeg and ffprobe are required on PATH.")

    ep_dir = resolve_episode(args.episode)
    work_dir = ep_dir / "work"
    out_dir = ep_dir / "outputs"
    final_mp4 = out_dir / "final.mp4"

    brand = load_brand()
    vid = brand["video"]
    aud = brand["audio"]
    qa_cfg = brand["qa"]

    checks: list[dict[str, str]] = []

    def add(name: str, status: str, detail: str) -> None:
        checks.append({"check": name, "status": status, "detail": detail})

    if not final_mp4.is_file():
        add("final_mp4_exists", "FAIL", f"Missing {final_mp4}")
        report = {"status": "FAIL", "checks": checks}
        json_dump(out_dir / "qa_report.json", report)
        print("QA FAILED: final.mp4 missing.")
        return 1

    info = probe_media(final_mp4)
    add(
        "resolution",
        "PASS" if (info["width"] == vid["width"] and info["height"] == vid["height"]) else "FAIL",
        f"{info['width']}x{info['height']} (expected {vid['width']}x{vid['height']})",
    )
    add(
        "fps",
        "PASS" if abs(info["fps"] - float(vid["fps"])) <= 0.05 else "FAIL",
        f"{info['fps']:.3f} fps (expected {vid['fps']})",
    )
    add(
        "video_codec_pix_fmt",
        "PASS" if (info["video_codec"] == "h264" and info["pix_fmt"] in ("yuv420p", "yuvj420p")) else "FAIL",
        f"{info['video_codec']} / {info['pix_fmt']} (expected h264 / yuv420p)",
    )
    add(
        "audio_stream",
        "PASS" if (info["audio_codec"] == "aac" and info["sample_rate"] == int(aud["sample_rate"])) else "FAIL",
        f"{info['audio_codec']} / {info['sample_rate']} Hz / {info['channels']} ch",
    )

    clean_vo = work_dir / "voiceover_clean.wav"
    if clean_vo.is_file():
        vo_dur = probe_media(clean_vo)["duration"]
        delta = abs(info["duration"] - vo_dur)
        if delta <= float(qa_cfg.get("duration_warn_sec", 0.5)):
            st = "PASS"
        elif delta <= float(qa_cfg.get("duration_fail_sec", 1.5)):
            st = "WARN"
        else:
            st = "FAIL"
        add("duration_vs_clean_vo", st, f"video={info['duration']:.2f}s vs clean_vo={vo_dur:.2f}s (delta={delta:.2f}s)")

    # Loudness check
    ln = run_cmd(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(final_mp4),
            "-af",
            "loudnorm=I=-14.0:TP=-1.0:LRA=11.0:print_format=json",
            "-vn",
            "-f",
            "null",
            "-",
        ]
    )
    lm = LOUDNORM_JSON_RE.search(ln.stderr or "")
    measured_lufs = None
    measured_tp = None
    if lm:
        m = json.loads(lm.group(0))
        measured_lufs = float(m["input_i"])
        measured_tp = float(m["input_tp"])
        target_i = float(aud.get("target_lufs", -14.0))
        diff = abs(measured_lufs - target_i)
        if diff <= float(qa_cfg.get("lufs_pass_tol", 1.0)):
            st = "PASS"
        elif diff <= float(qa_cfg.get("lufs_warn_tol", 2.0)):
            st = "WARN"
        else:
            st = "FAIL"
        add("integrated_loudness", st, f"{measured_lufs:.2f} LUFS (target {target_i:.1f})")

        if measured_tp <= float(qa_cfg.get("true_peak_pass_max", -0.5)):
            tp_st = "PASS"
        elif measured_tp <= float(qa_cfg.get("true_peak_warn_max", 0.0)):
            tp_st = "WARN"
        else:
            tp_st = "FAIL"
        add("true_peak", tp_st, f"{measured_tp:.2f} dBTP")
    else:
        add("integrated_loudness", "WARN", "Could not parse loudnorm measurement JSON.")

    # Black & freeze frame scan
    black_min = float(qa_cfg.get("black_min_sec", 1.5))
    freeze_min = float(qa_cfg.get("freeze_min_sec", 2.0))
    scan = run_cmd(
        [
            "ffmpeg",
            "-i",
            str(final_mp4),
            "-vf",
            f"blackdetect=d={black_min}:pix_th=0.05,freezedetect=n=0.003:d={freeze_min}",
            "-an",
            "-f",
            "null",
            "-",
        ],
        check=False,
    )
    blacks = [float(x) for x in BLACK_RE.findall(scan.stderr or "")]
    freezes = [float(x) for x in FREEZE_RE.findall(scan.stderr or "")]
    add(
        "black_frames",
        "PASS" if not blacks else ("WARN" if len(blacks) == 1 else "FAIL"),
        f"{len(blacks)} hit(s) >= {black_min}s" + (f" ({blacks})" if blacks else ""),
    )
    add(
        "freeze_frames",
        "PASS" if not freezes else "WARN",
        f"{len(freezes)} hit(s) >= {freeze_min}s" + (f" ({freezes})" if freezes else ""),
    )

    # Assembly soft warnings (e.g., missing music/SFX)
    asm_path = work_dir / "assembly_report.json"
    if asm_path.is_file():
        asm = json_load(asm_path)
        for w in asm.get("warnings", []):
            add("assembly_warning", "WARN", w)
        if not asm.get("music_used"):
            add("music_stem", "WARN", "Voiceover-only (no background music track found).")
        else:
            add("music_stem", "PASS", f"Used {Path(asm['music_used']).name}")

    # Thumbnail & packaging checks
    thumb = out_dir / "thumbnail.png"
    if thumb.is_file():
        with Image.open(thumb) as im:
            tw, th = im.size
        exp_tw, exp_th = int(brand["thumbnail"]["width"]), int(brand["thumbnail"]["height"])
        add("thumbnail_png", "PASS" if (tw == exp_tw and th == exp_th) else "WARN", f"{tw}x{th}")
    else:
        add("thumbnail_png", "WARN", "outputs/thumbnail.png not found.")

    pkg = out_dir / "packaging.md"
    if pkg.is_file() and pkg.stat().st_size > 100:
        add("packaging_md", "PASS", f"{pkg.stat().st_size} bytes")
    else:
        add("packaging_md", "WARN", "outputs/packaging.md missing or empty (generate before finishing).")

    frames = extract_spot_frames(final_mp4, out_dir / "qa_frames", info["duration"], count=5)

    statuses = {c["status"] for c in checks}
    overall = "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS")
    report: dict[str, Any] = {
        "status": overall,
        "final_mp4": str(final_mp4),
        "file_size_mb": round(final_mp4.stat().st_size / (1024 * 1024), 2),
        "duration_sec": round(info["duration"], 3),
        "measured_lufs": measured_lufs,
        "measured_true_peak_db": measured_tp,
        "qa_frames": frames,
        "checks": checks,
    }
    json_dump(out_dir / "qa_report.json", report)

    for c in checks:
        print(f"[{c['status']}] {c['check']}: {c['detail']}")
    print(f"\nQA overall: {overall} | Report: {out_dir / 'qa_report.json'}")
    return 1 if overall == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
