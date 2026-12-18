---
name: clean-report
description: 'Create clean, restrained, big-tech editorial PDF research reports and 1-page executive summaries using HTML/CSS, unified vector SVG charts, and Headless Chrome (Skia/PDF). Use when the user asks to write or typeset a research report, technical survey, whitepaper, or internal company briefing PDF (研报、调研报告、技术汇报、白皮书、一页核心发现).'
---

# clean-report

Produce calm, high-trust editorial PDF reports modeled on modern research lab publications (clear prose, unified vector charts, generous whitespace, zero decorative clutter).

## Core Philosophy (Subtractive Rules)

1. **Text is text**: Use a narrow, centered serif reading column (`5.35in` on Letter). Never add KPI dashboard grids, dark hero banners, colored callout boxes, decorative borders, drop shadows, or running top headers.
2. **Charts are charts**: Every figure sits in the exact same wide (`6.84in`) double warm mat (`.figure-mat > .figure-canvas`) with a crisp sans-serif caption below.
3. **One accent hue**: Keep 95%+ of the page in near-black ink and warm neutrals. Use a single `--accent` hue (default terracotta `#C85F3C`; override `:root { --accent: ... }` when a company brand color is requested).
4. **Two formats only**:
   - **Full Report (`mode-full`)**: Warm-stone cover → narrow-column prose + wide-frame charts + hairline tables → methodology & limitations endnote.
   - **1-Page Summary (`mode-summary`)**: Asymmetric 2-column executive brief (left bold-lead prose, right 3–4 compact vector chart cards) fitting strictly on 1 page.

## Workflow (4 Steps)

### 1. Decide Scope & Structure
- Confirm whether the user wants a **1-page summary**, a **multi-page full report**, or **both** (dual deliverables).
- Draft the outline with assertion-first prose: every key paragraph starts with a **bold conclusion sentence** (`<strong>...</strong>`).
- Never invent raw empirical logs; if using benchmark trends or illustrative models, disclose the exact scope in the closing **调研口径与局限性说明** section.

### 2. Generate Unified Vector Charts (`scripts/chart.py`)
Do **not** hand-write hundreds of lines of raw SVG when a standard chart fits. Write a compact JSON spec and run:

```bash
python3 <skill_dir>/scripts/chart.py spec.json -o chart.svg
```

Supported chart types (all share the exact same palette, L-axes, horizontal gridlines, and direct labels):
- `line`: Multi-series line chart (supports `"y_scale": "log"`, `"dashed": true`, direct right-end labels).
- `stacked_bar`: 100% vertical stacked bar chart with inline percentage labels and right legend.
- `hbar_stacked`: 100% horizontal stacked distribution bars with top inline legend.
- `dual`: Two side-by-side charts (`left` and `right`) inside one unified canvas.

Inline the generated `<svg>` directly inside `.figure-canvas` (full mode) or `.summary-card` (summary mode).

### 3. Assemble HTML with `styles/report.css`
- Link or inline `<skill_dir>/styles/report.css` so the HTML is self-contained.
- In `mode-full`, include `<div class="doc-running-title">报告简称（年份）</div>` at the top of `<body>` so `@bottom-left` prints the subtle footer automatically.
- Use `<table class="editorial">` for structured comparisons (hairline rules only, no zebra striping).
- Always keep `text-align: left` (never `justify` on narrow CJK/Latin mixed columns) and `font-variant-numeric: lining-nums tabular-nums` (already set in `report.css`).

### 4. Render & Visually Inspect (`scripts/render.py`)
Compile to PDF via local Chrome/Chromium/Edge:

```bash
python3 <skill_dir>/scripts/render.py report.html -o report.pdf --preview
```

- `--preview` exports PNGs of every page next to the PDF (using `uv run --with pypdfium2` when available).
- **Mandatory visual check**: Inspect every rendered page image before delivering. Check for:
  1. Label overlap or clipping in charts
  2. Single-character widows on the last line of paragraphs or table cells
  3. Awkward half-empty pages or unintended trailing blank pages
- Fix any defect in HTML/JSON, re-render, and confirm clean.

## Typography Note
`report.css` prioritizes **`Source Han Serif SC VF`** (Adobe/Google open-source variable serif with harmonized Latin & lining numerals) and falls back gracefully to `Charter` + `Songti SC`. On macOS, install once with:

```bash
brew install --cask font-source-han-serif-vf
```
