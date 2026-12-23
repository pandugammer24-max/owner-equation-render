"""Generate a 1280x720 dark editorial PNG thumbnail from the best video frame + Pillow typography."""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageStat

from _common import (
    ensure_cmd,
    font_candidates,
    hex_to_rgb,
    load_brand,
    load_pil_font,
    probe_media,
    resolve_episode,
    run_cmd,
)


def score_frame(img: Image.Image) -> float:
    """Heuristic score preferring sharp, high-contrast, non-blank frames."""
    gray = img.convert("L")
    contrast = ImageStat.Stat(gray).stddev[0]
    edges = gray.filter(ImageFilter.FIND_EDGES)
    sharpness = ImageStat.Stat(edges).mean[0]
    brightness = ImageStat.Stat(gray).mean[0]
    # Penalize near-black or blown-out frames.
    if brightness < 18 or brightness > 235:
        return 0.0
    return sharpness * 1.4 + contrast * 0.9


def pick_best_frame(video_path: Path, tmp_dir: Path, sample_count: int, frame_time: float | None) -> Path:
    tmp_dir.mkdir(parents=True, exist_ok=True)
    if frame_time is not None:
        out = tmp_dir / "chosen.png"
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-ss",
                f"{frame_time:.3f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                str(out),
            ]
        )
        return out

    dur = probe_media(video_path)["duration"]
    if dur <= 0:
        raise RuntimeError(f"Could not determine duration for {video_path}")

    best_score = -1.0
    best_path: Path | None = None
    for i in range(sample_count):
        frac = 0.15 + (0.70 * i / max(1, sample_count - 1))
        t = dur * frac
        cand = tmp_dir / f"cand_{i:02d}.png"
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-ss",
                f"{t:.3f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                str(cand),
            ]
        )
        with Image.open(cand) as im:
            sc = score_frame(im)
        if sc > best_score:
            best_score = sc
            best_path = cand
    if not best_path:
        raise RuntimeError("No candidate thumbnail frames could be extracted.")
    return best_path


def wrap_words(draw: ImageDraw.ImageDraw, text: str, font: Any, max_w: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if draw.textbbox((0, 0), cand, font=font)[2] <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description="Create outputs/thumbnail.png (1280x720) with Pillow.")
    parser.add_argument("--episode", required=True, help="Episode path or slug.")
    parser.add_argument("--headline", required=True, help="Short 2-4 word thumbnail hook.")
    parser.add_argument("--kicker", default="", help="Optional tiny uppercase kicker pill.")
    parser.add_argument("--accent-word", default="", help="Word to highlight in brand gold (default: last word).")
    parser.add_argument("--frame-time", type=float, default=None, help="Exact timestamp (sec) to extract frame.")
    parser.add_argument(
        "--image",
        default=None,
        help="Optional clean caption-free image filename inside inputs/broll/ (preferred over video frame).",
    )
    args = parser.parse_args()

    if not ensure_cmd("ffmpeg") or not ensure_cmd("ffprobe"):
        raise RuntimeError("ffmpeg and ffprobe are required on PATH.")

    ep_dir = resolve_episode(args.episode)
    brand = load_brand()
    t_cfg = brand["thumbnail"]
    pal = brand["palette"]
    tw, th = int(t_cfg["width"]), int(t_cfg["height"])

    if args.image:
        cand = ep_dir / "inputs" / "broll" / args.image
        if not cand.is_file():
            raise FileNotFoundError(f"Thumbnail source image not found: {cand}")
        frame_path = cand
    else:
        # Prefer first clean still image in inputs/broll/ to avoid faint burned-in captions.
        broll_dir = ep_dir / "inputs" / "broll"
        stills = sorted(
            p for p in broll_dir.iterdir()
            if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
        ) if broll_dir.is_dir() else []
        if stills and args.frame_time is None:
            frame_path = stills[-1]
        else:
            video_path = ep_dir / "outputs" / "final.mp4"
            if not video_path.is_file():
                raise FileNotFoundError(f"Missing {video_path}. Run assemble_video.py first.")
            frame_path = pick_best_frame(
                video_path,
                ep_dir / "work" / "thumb_candidates",
                int(t_cfg.get("sample_count", 10)),
                args.frame_time,
            )
    bg_rgb = hex_to_rgb(t_cfg.get("scrim_bg", "#141413"))
    accent_rgb = hex_to_rgb(t_cfg.get("accent_color", "#F2C94C"))
    white_rgb = hex_to_rgb(t_cfg.get("text_color", "#FFFFFF"))

    # Crop & shift source frame slightly right so text sits in dark left negative space.
    with Image.open(frame_path) as raw:
        raw = raw.convert("RGB")
        scale = max(tw / raw.width, th / raw.height)
        resized = raw.resize(
            (max(tw, math.ceil(raw.width * scale)), max(th, math.ceil(raw.height * scale))),
            Image.Resampling.LANCZOS,
        )
        left = max(0, (resized.width - tw) // 2)
        top = max(0, (resized.height - th) // 2)
        base = resized.crop((left, top, left + tw, top + th)).convert("RGBA")

    # Smooth zero-seam left-to-right dark gradient scrim (fades cleanly to alpha 0).
    scrim = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(scrim)
    max_alpha = int(t_cfg.get("scrim_max_alpha", 238))
    for x in range(tw):
        t = x / max(1, tw - 1)
        if t <= 0.28:
            a = max_alpha
        elif t <= 0.88:
            p = (t - 0.28) / 0.60
            # Smooth cosine ease-out to 0 with zero hard vertical seam.
            a = int(max_alpha * (0.5 * (1.0 + math.cos(math.pi * p))))
        else:
            a = 0
        s_draw.line([(x, 0), (x, th)], fill=(bg_rgb[0], bg_rgb[1], bg_rgb[2], max(0, min(255, a))))

    canvas = Image.alpha_composite(base, scrim)
    draw = ImageDraw.Draw(canvas)

    # Top gold accent bar
    draw.rectangle([0, 0, tw, 8], fill=accent_rgb + (255,))
    pad_x = 64
    y = 148

    if args.kicker.strip():
        k_font = load_pil_font(font_candidates(brand, "display_condensed", "display"), int(t_cfg.get("kicker_size", 28)))
        k_text = args.kicker.strip().upper()
        bbox = draw.textbbox((0, 0), k_text, font=k_font)
        kw = (bbox[2] - bbox[0]) + 32
        kh = (bbox[3] - bbox[1]) + 18
        draw.rounded_rectangle([pad_x, y, pad_x + kw, y + kh], radius=6, fill=accent_rgb + (255,))
        draw.text((pad_x + 16, y + 6), k_text, font=k_font, fill=bg_rgb + (255,))
        y += kh + 26

    # Headline with gold accent word
    headline = args.headline.strip().upper()
    words = headline.split()
    accent_target = args.accent_word.strip().upper() if args.accent_word.strip() else (words[-1] if words else "")
    h_size = int(t_cfg.get("headline_size", 92))
    h_font = load_pil_font(font_candidates(brand, "display", "body"), h_size)
    max_text_w = int(tw * 0.56)
    while h_size >= 52:
        h_font = load_pil_font(font_candidates(brand, "display", "body"), h_size)
        lines = wrap_words(draw, headline, h_font, max_text_w)
        if len(lines) <= 3:
            break
        h_size -= 6
    lines = wrap_words(draw, headline, h_font, max_text_w)[:3]

    line_h = int(h_size * 1.12)
    accent_used = False
    for ln in lines:
        x_cur = pad_x
        for token in ln.split():
            is_acc = (not accent_used) and token.strip(".,?!:$%") == accent_target.strip(".,?!:$%")
            color = accent_rgb + (255,) if is_acc else white_rgb + (255,)
            if is_acc:
                accent_used = True
            # Subtle shadow for mobile thumbnail readability
            draw.text((x_cur + 3, y + 4), token, font=h_font, fill=(0, 0, 0, 180))
            draw.text((x_cur, y), token, font=h_font, fill=color)
            x_cur += draw.textbbox((0, 0), token + " ", font=h_font)[2]
        y += line_h

    # Subtle bottom brand tag
    b_font = load_pil_font(font_candidates(brand, "display_condensed", "body"), 24)
    draw.rectangle([pad_x, th - 80, pad_x + 42, th - 76], fill=accent_rgb + (255,))
    draw.text((pad_x + 56, th - 92), brand.get("brand_name", "THE OWNER EQUATION").upper(), font=b_font, fill=white_rgb + (210,))

    out_png = ep_dir / "outputs" / "thumbnail.png"
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_png, format="PNG")
    print(f"Thumbnail generated: {out_png} ({tw}x{th}, source frame: {frame_path.name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
