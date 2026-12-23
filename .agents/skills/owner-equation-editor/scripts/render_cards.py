"""Render dark editorial 1920x1080 Pillow cards for `card` segments in work/storyboard.json."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from _common import font_candidates, hex_to_rgb, json_load, load_brand, load_pil_font, resolve_episode


def make_canvas(brand: dict[str, Any]) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    w = int(brand["video"]["width"])
    h = int(brand["video"]["height"])
    bg = hex_to_rgb(brand["palette"]["bg"])
    surface = hex_to_rgb(brand["palette"]["surface"])
    accent = hex_to_rgb(brand["palette"]["accent"])

    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)

    # Subtle vertical editorial gradient for depth (Clean Minimalist Finance dark SaaS vibe)
    for y in range(h):
        t = y / max(1, h - 1)
        blend = 0.25 * (1.0 - abs(t - 0.38) * 1.4)
        blend = max(0.0, blend)
        c = tuple(int(bg[i] * (1.0 - blend) + surface[i] * blend) for i in range(3))
        draw.line([(0, y), (w, y)], fill=c)

    # Crisp subtle minimalist dot grid
    grid_cfg = brand.get("grid", {})
    if grid_cfg.get("enabled", True):
        spacing = int(grid_cfg.get("dot_spacing", 48))
        radius = max(1, int(grid_cfg.get("dot_radius", 2)))
        dot_color = hex_to_rgb(pal_or_default(brand, "grid_dot", "#1E2530"))
        for gx in range(spacing // 2, w, spacing):
            for gy in range(spacing // 2, h, spacing):
                draw.ellipse([gx - radius, gy - radius, gx + radius, gy + radius], fill=dot_color)

    # Subtle top accent bar
    draw.rectangle([0, 0, w, 6], fill=accent)
    # Corner hairline brand mark
    font_small = load_pil_font(font_candidates(brand, "display_condensed", "body"), 22)
    brand_label = brand.get("brand_name", "THE OWNER EQUATION").upper()
    draw.text((brand["layout"]["safe_margin_x"], 48), brand_label, font=font_small, fill=hex_to_rgb(brand["palette"]["text_secondary"]))
    return img, draw


def pal_or_default(brand: dict[str, Any], key: str, default: str) -> str:
    return str(brand.get("palette", {}).get(key, default))


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: Any, max_width: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for word in words[1:]:
        cand = f"{cur} {word}"
        bbox = draw.textbbox((0, 0), cand, font=font)
        if bbox[2] - bbox[0] <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def fit_text_block(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_paths: list[str],
    start_size: int,
    min_size: int,
    max_width: int,
    max_lines: int,
) -> tuple[Any, list[str], int]:
    size = start_size
    while size >= min_size:
        font = load_pil_font(font_paths, size)
        lines = wrap_lines(draw, text, font, max_width)
        if len(lines) <= max_lines:
            return font, lines, int(size * 1.18)
        size -= 4
    font = load_pil_font(font_paths, min_size)
    return font, wrap_lines(draw, text, font, max_width)[:max_lines], int(min_size * 1.18)


def draw_kicker(draw: ImageDraw.ImageDraw, text: str, x: int, y: int, brand: dict[str, Any]) -> int:
    if not text:
        return y
    accent = hex_to_rgb(brand["palette"]["accent"])
    font = load_pil_font(font_candidates(brand, "display_condensed", "display"), 28)
    label = text.upper()
    draw.rectangle([x, y + 6, x + 26, y + 10], fill=accent)
    draw.text((x + 40, y - 6), label, font=font, fill=accent)
    return y + 52


def render_title_card(card: dict[str, Any], brand: dict[str, Any]) -> Image.Image:
    img, draw = make_canvas(brand)
    pal = brand["palette"]
    x = brand["layout"]["safe_margin_x"]
    w = brand["video"]["width"] - 2 * x
    safe_bottom = brand["video"]["height"] - brand["layout"]["caption_safe_bottom_px"]

    y = 250
    y = draw_kicker(draw, card.get("kicker", ""), x, y, brand)
    h_font, h_lines, lh = fit_text_block(
        draw, card.get("headline", ""), font_candidates(brand, "display", "body"), 92, 48, w, 3
    )
    for ln in h_lines:
        draw.text((x, y), ln, font=h_font, fill=hex_to_rgb(pal["text_primary"]))
        y += lh

    y += 18
    draw.rectangle([x, y, x + 120, y + 5], fill=hex_to_rgb(pal["accent"]))
    y += 32

    sub = (card.get("subtext") or "").strip()
    if sub and y < safe_bottom - 40:
        s_font, s_lines, s_lh = fit_text_block(
            draw, sub, font_candidates(brand, "body"), 38, 26, int(w * 0.85), 2
        )
        for ln in s_lines:
            if y + s_lh > safe_bottom:
                break
            draw.text((x, y), ln, font=s_font, fill=hex_to_rgb(pal["text_secondary"]))
            y += s_lh
    return img


def render_stat_card(card: dict[str, Any], brand: dict[str, Any]) -> Image.Image:
    img, draw = make_canvas(brand)
    pal = brand["palette"]
    x = brand["layout"]["safe_margin_x"]
    w = brand["video"]["width"] - 2 * x
    safe_bottom = brand["video"]["height"] - brand["layout"]["caption_safe_bottom_px"]

    y = 195
    y = draw_kicker(draw, card.get("kicker", "KEY METRIC"), x, y, brand)

    val = (card.get("value") or card.get("headline", "")).strip()
    val_font, val_lines, val_lh = fit_text_block(
        draw, val, font_candidates(brand, "display_condensed", "display"), 186, 86, w, 1
    )
    for ln in val_lines:
        draw.text((x, y), ln, font=val_font, fill=hex_to_rgb(pal["accent"]))
        y += val_lh

    label = card.get("headline", "").strip() if card.get("value") else (card.get("subtext") or "").strip()
    if label:
        l_font, l_lines, l_lh = fit_text_block(
            draw, label, font_candidates(brand, "display", "body"), 56, 32, int(w * 0.88), 2
        )
        for ln in l_lines:
            draw.text((x, y), ln, font=l_font, fill=hex_to_rgb(pal["text_primary"]))
            y += l_lh

    delta = (card.get("delta") or "").strip()
    if delta and y + 60 < safe_bottom:
        y += 22
        is_neg = delta.startswith("-")
        pill_color = hex_to_rgb(pal["negative"] if is_neg else pal["positive"])
        d_font = load_pil_font(font_candidates(brand, "display"), 32)
        bbox = draw.textbbox((0, 0), delta, font=d_font)
        pw = (bbox[2] - bbox[0]) + 44
        draw.rounded_rectangle([x, y, x + pw, y + 54], radius=8, fill=hex_to_rgb(pal["surface"]), outline=pill_color, width=2)
        draw.text((x + 22, y + 8), delta, font=d_font, fill=pill_color)

    note = (card.get("source_note") or "").strip()
    if note:
        n_font = load_pil_font(font_candidates(brand, "body"), 22)
        draw.text((x, safe_bottom - 34), note, font=n_font, fill=hex_to_rgb(pal["text_secondary"]))
    return img


def render_chart_card(card: dict[str, Any], brand: dict[str, Any]) -> Image.Image:
    img, draw = make_canvas(brand)
    pal = brand["palette"]
    x = brand["layout"]["safe_margin_x"]
    w = brand["video"]["width"] - 2 * x
    safe_bottom = brand["video"]["height"] - brand["layout"]["caption_safe_bottom_px"]

    y = 140
    y = draw_kicker(draw, card.get("kicker", "DATA BREAKDOWN"), x, y, brand)
    h_font, h_lines, lh = fit_text_block(
        draw, card.get("headline", ""), font_candidates(brand, "display", "body"), 58, 34, w, 2
    )
    for ln in h_lines:
        draw.text((x, y), ln, font=h_font, fill=hex_to_rgb(pal["text_primary"]))
        y += lh

    values = card.get("chart_values") or []
    y += 38
    avail_h = max(120, safe_bottom - y - 40)
    row_h = min(110, avail_h // max(1, len(values)))
    label_w = int(w * 0.28)
    bar_x = x + label_w + 24
    bar_max_w = w - label_w - 220
    max_abs = max((abs(float(v.get("value", 0))) for v in values), default=1.0) or 1.0

    lbl_font = load_pil_font(font_candidates(brand, "body"), 32)
    val_font = load_pil_font(font_candidates(brand, "display_condensed", "display"), 34)
    color_map = {
        "accent": pal["accent"],
        "neutral": pal["text_secondary"],
        "positive": pal["positive"],
        "negative": pal["negative"],
    }

    for item in values:
        lbl = str(item.get("label", ""))
        num = float(item.get("value", 0))
        disp = str(item.get("display") or f"{num:g}")
        c_key = item.get("color", "accent")
        bar_col = hex_to_rgb(color_map.get(c_key, pal["accent"]))

        bar_h = min(46, max(28, int(row_h * 0.48)))
        bar_y = y + (row_h - bar_h) // 2
        # Track background
        draw.rounded_rectangle([bar_x, bar_y, bar_x + bar_max_w, bar_y + bar_h], radius=6, fill=hex_to_rgb(pal["surface"]))
        # Active bar
        frac = min(1.0, abs(num) / max_abs)
        bw = max(10, int(bar_max_w * frac))
        draw.rounded_rectangle([bar_x, bar_y, bar_x + bw, bar_y + bar_h], radius=6, fill=bar_col)
        # Label + value
        draw.text((x, bar_y + 2), lbl[:26], font=lbl_font, fill=hex_to_rgb(pal["text_primary"]))
        draw.text((bar_x + bar_max_w + 24, bar_y + 1), disp, font=val_font, fill=bar_col)
        y += row_h

    note = (card.get("source_note") or "").strip()
    if note:
        n_font = load_pil_font(font_candidates(brand, "body"), 22)
        draw.text((x, safe_bottom - 30), note, font=n_font, fill=hex_to_rgb(pal["text_secondary"]))
    return img


def render_quote_card(card: dict[str, Any], brand: dict[str, Any]) -> Image.Image:
    img, draw = make_canvas(brand)
    pal = brand["palette"]
    x = brand["layout"]["safe_margin_x"]
    w = brand["video"]["width"] - 2 * x

    mark_font = load_pil_font(font_candidates(brand, "serif", "display"), 180)
    draw.text((x - 10, 150), "“", font=mark_font, fill=hex_to_rgb(pal["accent"]))

    y = 290
    q_font, q_lines, q_lh = fit_text_block(
        draw, card.get("headline", ""), font_candidates(brand, "serif", "display"), 64, 38, int(w * 0.92), 4
    )
    for ln in q_lines:
        draw.text((x, y), ln, font=q_font, fill=hex_to_rgb(pal["text_primary"]))
        y += q_lh

    attr = (card.get("attribution") or "").strip()
    if attr:
        y += 30
        a_font = load_pil_font(font_candidates(brand, "display_condensed", "body"), 32)
        draw.text((x, y), f"— {attr.upper()}", font=a_font, fill=hex_to_rgb(pal["accent"]))
    return img


def render_list_card(card: dict[str, Any], brand: dict[str, Any]) -> Image.Image:
    img, draw = make_canvas(brand)
    pal = brand["palette"]
    x = brand["layout"]["safe_margin_x"]
    w = brand["video"]["width"] - 2 * x
    safe_bottom = brand["video"]["height"] - brand["layout"]["caption_safe_bottom_px"]

    y = 140
    y = draw_kicker(draw, card.get("kicker", "KEY TAKEAWAYS"), x, y, brand)
    h_font, h_lines, lh = fit_text_block(
        draw, card.get("headline", ""), font_candidates(brand, "display", "body"), 60, 36, w, 2
    )
    for ln in h_lines:
        draw.text((x, y), ln, font=h_font, fill=hex_to_rgb(pal["text_primary"]))
        y += lh

    items = (card.get("items") or [])[:4]
    y += 32
    avail_h = max(120, safe_bottom - y - 16)
    gap = 18
    box_h = min(110, (avail_h - gap * max(0, len(items) - 1)) // max(1, len(items)))
    num_font = load_pil_font(font_candidates(brand, "display_condensed", "display"), 38)
    it_font = load_pil_font(font_candidates(brand, "body"), 34)

    for idx, text in enumerate(items, start=1):
        draw.rounded_rectangle(
            [x, y, x + w, y + box_h],
            radius=10,
            fill=hex_to_rgb(pal["surface"]),
            outline=hex_to_rgb(pal["border"]),
            width=2,
        )
        draw.text((x + 28, y + (box_h - 42) // 2), f"0{idx}", font=num_font, fill=hex_to_rgb(pal["accent"]))
        draw.text((x + 110, y + (box_h - 40) // 2), str(text)[:72], font=it_font, fill=hex_to_rgb(pal["text_primary"]))
        y += box_h + gap
    return img


RENDERERS = {
    "title": render_title_card,
    "stat": render_stat_card,
    "chart": render_chart_card,
    "quote": render_quote_card,
    "list": render_list_card,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Render editorial PNG cards for storyboard card segments.")
    parser.add_argument("--episode", required=True, help="Episode path or slug.")
    args = parser.parse_args()

    ep_dir = resolve_episode(args.episode)
    work_dir = ep_dir / "work"
    cards_dir = work_dir / "cards"
    cards_dir.mkdir(parents=True, exist_ok=True)

    sb = json_load(work_dir / "storyboard.json")
    brand = load_brand()
    count = 0
    for seg in sb.get("segments", []):
        if seg.get("type") != "card":
            continue
        card = seg["card"]
        tmpl = card["template"]
        renderer = RENDERERS.get(tmpl, render_title_card)
        img = renderer(card, brand)
        out_path = cards_dir / f"{seg['id']}.png"
        img.save(out_path, format="PNG")
        count += 1

    print(f"Rendered {count} editorial card(s) -> {cards_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
