#!/usr/bin/env python3
"""
clean-report v0.1.0 — Zero-dependency unified vector SVG chart generator.

Supported types:
  - line          (linear or log y-axis, solid/dashed series, direct right-end labels)
  - stacked_bar   (100% vertical stacked bars with inline % labels + right legend)
  - hbar_stacked  (100% horizontal stacked bars with top inline legend)
  - dual          (side-by-side left & right sub-charts in one unified SVG)

Usage:
  python3 chart.py spec.json -o chart.svg
  python3 chart.py spec.json --accent "#1B5E8A"
"""

import argparse
import html
import json
import math
import sys
from pathlib import Path

FONT_SANS = "'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Helvetica Neue', Arial, sans-serif"

DEFAULT_PALETTE = {
    "accent": "#C85F3C",
    "accent_dark": "#8E3D23",
    "accent_soft": "#D99577",
    "gray_dark": "#6B6862",
    "gray_mid": "#9A968E",
    "gray_light": "#D5D0C6",
    "grid": "#EAE6DD",
    "axis": "#ABA69C",
    "tick": "#7A766E",
    "ink": "#2B2A27",
}

ROLE_COLORS = {
    "accent": "accent",
    "accent_dark": "accent_dark",
    "accent_soft": "accent_soft",
    "gray": "gray_dark",
    "gray_dark": "gray_dark",
    "gray_mid": "gray_mid",
    "gray_light": "gray_light",
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def resolve_color(series_or_item: dict, idx: int, palette: dict) -> str:
    if "color" in series_or_item and series_or_item["color"].startswith("#"):
        return series_or_item["color"]
    role = series_or_item.get("role")
    if role in ROLE_COLORS:
        return palette[ROLE_COLORS[role]]
    order = [palette["accent"], palette["accent_soft"], palette["gray_dark"], palette["accent_dark"], palette["gray_mid"]]
    return order[idx % len(order)]


def y_map(val: float, y_min: float, y_max: float, top: float, bottom: float, log_scale: bool) -> float:
    if log_scale:
        v = max(val, y_min)
        ratio = (math.log10(v) - math.log10(y_min)) / (math.log10(y_max) - math.log10(y_min))
    else:
        ratio = (val - y_min) / (y_max - y_min)
    return bottom - ratio * (bottom - top)


def render_line_inner(spec: dict, x0: float, y0: float, width: float, height: float, palette: dict) -> list[str]:
    els = []
    title = spec.get("title")
    top = y0 + (22 if title else 12)
    bottom = y0 + height - (32 if spec.get("x_title") else 22)
    left = x0 + 42
    right = x0 + width - (96 if spec.get("direct_labels", True) else 16)

    if title:
        els.append(f'<text x="{left}" y="{y0 + 11}" font-family="{FONT_SANS}" font-size="9" font-weight="600" fill="#3E3C38">{esc(title)}</text>')

    x_labels = spec["x"]
    n = len(x_labels)
    y_ticks = spec["y_ticks"]
    y_labels = spec.get("y_labels", [str(t) for t in y_ticks])
    log_scale = spec.get("y_scale") == "log"
    y_min, y_max = min(y_ticks), max(y_ticks)

    # Horizontal gridlines & Y ticks
    for tick_val, tick_lbl in zip(y_ticks, y_labels):
        yy = y_map(tick_val, y_min, y_max, top, bottom, log_scale)
        if abs(yy - bottom) > 1:
            els.append(f'<line x1="{left:.1f}" y1="{yy:.1f}" x2="{right:.1f}" y2="{yy:.1f}" stroke="{palette["grid"]}" stroke-width="0.8" />')
        els.append(f'<text x="{left - 6:.1f}" y="{yy + 3:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="8.5" fill="{palette["tick"]}">{esc(tick_lbl)}</text>')

    # L-shaped axes
    els.append(f'<line x1="{left:.1f}" y1="{top - 4:.1f}" x2="{left:.1f}" y2="{bottom:.1f}" stroke="{palette["axis"]}" stroke-width="0.9" />')
    els.append(f'<line x1="{left:.1f}" y1="{bottom:.1f}" x2="{right:.1f}" y2="{bottom:.1f}" stroke="{palette["axis"]}" stroke-width="0.9" />')

    # X positions & ticks
    pad_x = 16
    xs = [left + pad_x + (i * (right - left - 2 * pad_x) / max(n - 1, 1)) for i in range(n)]
    for x_pos, lbl in zip(xs, x_labels):
        els.append(f'<line x1="{x_pos:.1f}" y1="{bottom:.1f}" x2="{x_pos:.1f}" y2="{bottom + 3.5:.1f}" stroke="{palette["axis"]}" stroke-width="0.8" />')
        els.append(f'<text x="{x_pos:.1f}" y="{bottom + 14:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.5" fill="{palette["tick"]}">{esc(lbl)}</text>')

    if spec.get("x_title"):
        cx = (left + right) / 2
        els.append(f'<text x="{cx:.1f}" y="{bottom + 28:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.5" fill="#6E6A62">{esc(spec["x_title"])}</text>')

    # Series polylines & collect right-end labels for anti-collision
    end_labels = []
    for idx, s in enumerate(spec["series"]):
        color = resolve_color(s, idx, palette)
        vals = s["values"]
        pts = []
        for x_pos, v in zip(xs, vals):
            if v is not None:
                yy = y_map(v, y_min, y_max, top, bottom, log_scale)
                pts.append((x_pos, yy))
        if not pts:
            continue
        dash = ' stroke-dasharray="4,2.8"' if s.get("dashed") else ""
        sw = s.get("stroke_width", 1.8 if idx == 0 else 1.5)
        pts_str = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        els.append(f'<polyline fill="none" stroke="{color}" stroke-width="{sw}"{dash} points="{pts_str}" />')
        for j, (px, py) in enumerate(pts):
            r = 2.6 if j == len(pts) - 1 else 2.0
            els.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r}" fill="{color}" />')

        if spec.get("direct_labels", True):
            last_x, last_y = pts[-1]
            end_labels.append({
                "x": last_x + 7,
                "y": last_y,
                "name": s.get("name", ""),
                "end_value": s.get("end_value", ""),
                "color": color,
                "bold": idx == 0,
            })

    # Simple vertical anti-collision pass for right-end labels
    end_labels.sort(key=lambda d: d["y"])
    min_gap = 22 if any(d["end_value"] for d in end_labels) else 13
    for i in range(1, len(end_labels)):
        if end_labels[i]["y"] - end_labels[i - 1]["y"] < min_gap:
            end_labels[i]["y"] = end_labels[i - 1]["y"] + min_gap

    for d in end_labels:
        fw = "600" if d["bold"] else "500"
        if d["end_value"]:
            els.append(f'<text x="{d["x"]:.1f}" y="{d["y"] - 1:.1f}" font-family="{FONT_SANS}" font-size="8.8" font-weight="600" fill="{d["color"]}">{esc(d["end_value"])}</text>')
            els.append(f'<text x="{d["x"]:.1f}" y="{d["y"] + 10:.1f}" font-family="{FONT_SANS}" font-size="8.3" font-weight="{fw}" fill="{d["color"]}">{esc(d["name"])}</text>')
        else:
            els.append(f'<text x="{d["x"]:.1f}" y="{d["y"] + 3:.1f}" font-family="{FONT_SANS}" font-size="8.6" font-weight="{fw}" fill="{d["color"]}">{esc(d["name"])}</text>')

    return els


def render_stacked_bar_inner(spec: dict, x0: float, y0: float, width: float, height: float, palette: dict) -> list[str]:
    els = []
    title = spec.get("title")
    top = y0 + (22 if title else 12)
    bottom = y0 + height - 22
    left = x0 + 38
    legend_w = 104
    right = x0 + width - legend_w

    if title:
        els.append(f'<text x="{left}" y="{y0 + 11}" font-family="{FONT_SANS}" font-size="9" font-weight="600" fill="#3E3C38">{esc(title)}</text>')

    # Y gridlines (0%, 50%, 100%)
    chart_h = bottom - top
    for pct in [100, 50, 0]:
        yy = bottom - (pct / 100.0) * chart_h
        stroke = palette["axis"] if pct == 0 else palette["grid"]
        sw = 0.9 if pct == 0 else 0.8
        els.append(f'<line x1="{left:.1f}" y1="{yy:.1f}" x2="{right:.1f}" y2="{yy:.1f}" stroke="{stroke}" stroke-width="{sw}" />')
        els.append(f'<text x="{left - 6:.1f}" y="{yy + 3:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="8.5" fill="{palette["tick"]}">{pct}%</text>')

    cats = spec["categories"]
    segs = spec["segments"]  # bottom-to-top or top-to-bottom? Expect bottom-to-top in spec, legend shown top-to-bottom!
    n = len(cats)
    slot = (right - left - 16) / max(n, 1)
    bar_w = min(36.0, slot * 0.64)

    seg_colors = [resolve_color(seg, i, palette) for i, seg in enumerate(segs)]

    for ci, cat in enumerate(cats):
        bx = left + 8 + ci * slot + (slot - bar_w) / 2
        cur_y = bottom
        for si, seg in enumerate(segs):
            val = seg["values"][ci]
            h = (val / 100.0) * chart_h
            ry = cur_y - h
            gap = 0.8 if si > 0 and h > 2 else 0
            els.append(f'<rect x="{bx:.1f}" y="{ry:.1f}" width="{bar_w:.1f}" height="{max(0, h - gap):.1f}" fill="{seg_colors[si]}" />')
            if seg.get("show_label") and val >= 14:
                txt_col = "#FFFFFF" if seg.get("role") in ("accent", "accent_dark", "gray_dark") else palette["ink"]
                els.append(f'<text x="{bx + bar_w / 2:.1f}" y="{ry + h / 2 + 3:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.2" font-weight="600" fill="{txt_col}">{val}%</text>')
            cur_y = ry
        els.append(f'<text x="{bx + bar_w / 2:.1f}" y="{bottom + 14:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.3" fill="{palette["tick"]}">{esc(cat)}</text>')

    # Right legend (top-to-bottom matching visual stack order)
    lx = right + 12
    ly_start = top + max(10, (chart_h - len(segs) * 20) / 2)
    for idx_rev, si in enumerate(reversed(range(len(segs)))):
        ly = ly_start + idx_rev * 20
        seg = segs[si]
        fw = "600" if seg.get("role") == "accent" else "400"
        tc = palette["ink"] if seg.get("role") == "accent" else "#5A5751"
        els.append(f'<rect x="{lx:.1f}" y="{ly:.1f}" width="8" height="8" rx="1" fill="{seg_colors[si]}" />')
        els.append(f'<text x="{lx + 12:.1f}" y="{ly + 7.2:.1f}" font-family="{FONT_SANS}" font-size="8.2" font-weight="{fw}" fill="{tc}">{esc(seg["name"])}</text>')

    return els


def render_hbar_stacked_inner(spec: dict, x0: float, y0: float, width: float, height: float, palette: dict) -> list[str]:
    els = []
    left = x0 + 116
    right = x0 + width - 20
    top = y0 + 26
    bottom = y0 + height - 22
    chart_w = right - left

    segs = spec["segments"]
    cats = spec["categories"]
    seg_colors = [resolve_color(seg, i, palette) for i, seg in enumerate(segs)]

    # Top inline legend
    lx = left
    for si, seg in enumerate(segs):
        els.append(f'<rect x="{lx:.1f}" y="{y0 + 4:.1f}" width="8" height="8" rx="1" fill="{seg_colors[si]}" />')
        els.append(f'<text x="{lx + 12:.1f}" y="{y0 + 11.2:.1f}" font-family="{FONT_SANS}" font-size="8.3" fill="#3E3C38">{esc(seg["name"])}</text>')
        lx += max(74, len(seg["name"]) * 9.5 + 26)

    # Vertical reference gridlines (0%, 25%, 50%, 75%, 100%)
    for pct in [0, 25, 50, 75, 100]:
        xx = left + (pct / 100.0) * chart_w
        stroke = palette["axis"] if pct == 0 else palette["grid"]
        sw = 0.9 if pct == 0 else 0.7
        els.append(f'<line x1="{xx:.1f}" y1="{top - 4:.1f}" x2="{xx:.1f}" y2="{bottom:.1f}" stroke="{stroke}" stroke-width="{sw}" />')
        els.append(f'<text x="{xx:.1f}" y="{bottom + 14:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.3" fill="{palette["tick"]}">{pct}%</text>')

    n = len(cats)
    row_step = (bottom - top) / max(n, 1)
    bar_h = min(21.0, row_step * 0.62)

    for ci, cat in enumerate(cats):
        by = top + ci * row_step + (row_step - bar_h) / 2
        els.append(f'<text x="{left - 8:.1f}" y="{by + bar_h / 2 + 3:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="8.5" fill="{palette["ink"]}">{esc(cat)}</text>')
        cur_x = left
        for si, seg in enumerate(segs):
            val = seg["values"][ci]
            w = (val / 100.0) * chart_w
            gap = 1.0 if si > 0 and w > 2 else 0
            els.append(f'<rect x="{cur_x + gap:.1f}" y="{by:.1f}" width="{max(0, w - gap):.1f}" height="{bar_h:.1f}" fill="{seg_colors[si]}" />')
            if val >= 14:
                txt_col = "#FFFFFF" if seg.get("role") in ("accent", "accent_dark", "gray_dark", "gray_mid") else palette["ink"]
                els.append(f'<text x="{cur_x + w / 2:.1f}" y="{by + bar_h / 2 + 3:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.2" font-weight="600" fill="{txt_col}">{val}%</text>')
            cur_x += w

    return els


def render_chart(spec: dict, accent_override: str | None = None) -> str:
    palette = dict(DEFAULT_PALETTE)
    if accent_override:
        palette["accent"] = accent_override
    elif "accent" in spec:
        palette["accent"] = spec["accent"]

    ctype = spec["type"]
    w = float(spec.get("width", 600))
    h = float(spec.get("height", 210 if ctype != "hbar_stacked" else 180))

    els: list[str] = []
    if ctype == "line":
        els = render_line_inner(spec, 0, 0, w, h, palette)
    elif ctype == "stacked_bar":
        els = render_stacked_bar_inner(spec, 0, 0, w, h, palette)
    elif ctype == "hbar_stacked":
        els = render_hbar_stacked_inner(spec, 0, 0, w, h, palette)
    elif ctype == "dual":
        gap = 20
        half_w = (w - gap) / 2
        for side_spec, sx in [(spec["left"], 0), (spec["right"], half_w + gap)]:
            st = side_spec["type"]
            if st == "line":
                els.extend(render_line_inner(side_spec, sx, 0, half_w, h, palette))
            elif st == "stacked_bar":
                els.extend(render_stacked_bar_inner(side_spec, sx, 0, half_w, h, palette))
            else:
                raise ValueError(f"Unsupported dual panel type: {st}")
    else:
        raise ValueError(f"Unsupported chart type: {ctype}")

    body = "\n  ".join(els)
    return f'<svg viewBox="0 0 {int(w)} {int(h)}" xmlns="http://www.w3.org/2000/svg">\n  {body}\n</svg>\n'


def main():
    parser = argparse.ArgumentParser(description="Generate clean editorial vector SVG charts.")
    parser.add_argument("spec", help="Path to chart JSON spec")
    parser.add_argument("-o", "--output", help="Output SVG file path (defaults to stdout)")
    parser.add_argument("--accent", help="Override primary accent hex color, e.g. #1B5E8A")
    args = parser.parse_args()

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    svg = render_chart(spec, accent_override=args.accent)

    if args.output:
        Path(args.output).write_text(svg, encoding="utf-8")
        print(f"Wrote {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(svg)


if __name__ == "__main__":
    main()
