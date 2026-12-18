---
name: clean-report
description: 'Create clean, restrained, big-tech editorial PDF research reports and 1-page executive summaries using HTML/CSS, unified vector SVG charts, and Headless Chrome (Skia/PDF). Use when the user asks to write or typeset a research report, technical survey, whitepaper, or internal company briefing PDF (研报、调研报告、技术汇报、白皮书、一页核心发现).'
---

# clean-report

Produce calm, high-trust editorial PDF reports modeled on modern research lab publications. This skill defines **taste, first principles, and compatibility baselines**—never rigid molds that cap what a capable model can design for a specific dataset or narrative.

## Guiding First Principles

1. **Maximize Data-Ink & Media Hierarchy (Tufte)**: Every mark on the page must carry meaning. Strip chartjunk—no dark hero banners, KPI dashboard cards, colored callout boxes, drop shadows, zebra stripes, or top running headers. Prefer direct labels next to data over detached legends. Follow a strict **Chart → Prose → Table** hierarchy: use a vector chart for any comparison, trend, or distribution; use prose or bold-lead lists for plans, issues, or timelines; treat tables as a **last resort** strictly for exact lookup reference (usually in an appendix).
2. **Conclusion First (Minto)**: Lead every section and key paragraph with a **bold assertion sentence** (`<strong>...</strong>`), followed by crisp evidence. A busy reader scanning only bold leads should grasp the full argument in 30 seconds.
3. **Active Whitespace, Single-Column Flow & Continuity (Bringhurst / Butterick)**: Text is text—keep prose and cover metadata in a calm **single-column vertical flow** (`5.35in`, ~30–38 CJK chars/line); never force multi-column metadata grids or 4-column KPI strips that squeeze text into awkward line wraps. Charts are charts—frame them in the wide double warm mat (`6.84in`, `.figure-mat > .figure-canvas`). Never place a bare table or chart directly under a heading—always lead with a brief framing paragraph. Tables hold scannable phrases and numbers (1–2 lines per cell), never dense prose paragraphs.
4. **Clear, Jargon-Free Prose (Zinsser)**: Clarity is half of visual elegance. Before typesetting, distill clunky jargon, literal translations, and internal slang into plain, accurate language (keep exact data definitions and original terms in parentheses only when needed). Respect verbatim wording only if the user explicitly asks not to edit the text.

## Visual Baseline (Restrained Defaults)

- **One accent hue**: Keep 95%+ of the page in near-black ink and warm neutrals. Use a single `--accent` hue (default terracotta `#C85F3C`; override `:root { --accent: ... }` for a company brand color).
- **Two formats**:
  - **Full Report (`mode-full`)**: Warm-stone cover → narrow-column prose + wide-frame charts + hairline tables → methodology & limitations endnote.
  - **1-Page Summary (`mode-summary`)**: Asymmetric 2-column executive brief (left bold-lead prose, right compact vector chart cards) fitting strictly on 1 page.

## Workflow (4 Steps)

### 1. Clarify Prose & Structure (Extract Facts, Discard Form)
- When refactoring an existing PDF, deck, or doc, **discard its original pages, tables, and multi-column layouts first**—extract only the raw facts, numbers, and core claims, then design the narrative from scratch.
- Confirm whether the user wants a **1-page summary**, a **multi-page full report**, or **both**.
- Edit for clarity and narrative rhythm first: assertion-first paragraphs, concise scannable appendix tables, and an honest closing **调研口径与局限性说明** (never fabricate raw empirical logs).
- Use `.section-break` sparingly (typically only before appendices or major thematic shifts) so pages flow naturally without half-empty trailing pages.

### 2. Design Unified Vector Charts (Free-Form SVG or `scripts/chart.py`)
- Choose whatever chart form best reveals the data—do **not** force data into a preset template if a custom vector SVG tells the story cleaner.
- Keep all charts in a report visually unified: same warm-neutral palette (`#EAE6DD` gridlines, `#ABA69C` L-axes, `#7A766E` ticks, single `--accent` + muted grays), crisp sans-serif labels, and direct annotations.
- For common standard charts (`line`, `stacked_bar`, `hbar_stacked`, `dual`), `scripts/chart.py` is available as an optional zero-dependency shortcut:
  ```bash
  python3 <skill_dir>/scripts/chart.py spec.json -o chart.svg
  ```
- Inline `<svg>` directly inside `.figure-canvas` (full mode) or `.summary-card` (summary mode).

### 3. Assemble Self-Contained HTML with `styles/report.css`
- Inline `<skill_dir>/styles/report.css` so the HTML renders identically anywhere.
- **Chromium Footer Compatibility**: Headless Chrome does not reliably support CSS `string-set`. Set the subtle bottom-left running title directly inside a `<style>` block in `mode-full`:
  ```css
  @page { @bottom-left { content: "报告简称（年份）"; } }
  ```
- **Inline Code & Proper Nouns**: Use `<code>` / `.mono` (sized at `0.88em` in `report.css` to match CJK/Latin x-height) only for commands, paths, or config flags. Ordinary technical terms, queue names, or job names in headings and sans-serif tables read cleaner in the container's native font without introducing a third font family.
- Use `<table class="editorial">` for structured comparisons (generous column gutters, hairline rules only). Keep `text-align: left` and `font-variant-numeric: lining-nums tabular-nums`.

### 4. Render & Visually Inspect (`scripts/render.py`)
Compile to PDF via local Chrome/Chromium/Edge and export page previews:

```bash
python3 <skill_dir>/scripts/render.py report.html -o report.pdf --preview
```

- **Mandatory visual check**: Inspect every rendered page PNG before delivering. Check for:
  1. Chart label overlap, clipping, or visual clutter
  2. Single-character widows on the last line of paragraphs or table cells
  3. Cramped table columns or awkward half-empty / trailing pages
- Fix any defect, re-render, and confirm clean.

## Typography Note
`report.css` prioritizes **`Source Han Serif SC VF`** (Adobe/Google open-source variable serif with harmonized Latin & lining numerals) and falls back gracefully to `Charter` + `Songti SC`. On macOS, install once with:

```bash
brew install --cask font-source-han-serif-vf
```
