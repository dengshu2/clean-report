---
name: clean-report
description: 'Create clean, restrained, big-tech editorial PDF research reports and 1-page executive summaries using HTML/CSS, unified vector SVG charts, and Headless Chrome (Skia/PDF). Use when the user asks to write or typeset a research report, technical survey, whitepaper, or internal company briefing PDF (研报、调研报告、技术汇报、白皮书、一页核心发现).'
---

# clean-report

Produce calm, high-trust editorial PDF reports modeled on modern research lab publications. This skill defines **taste, first principles, and compatibility baselines**, never rigid molds that cap what a capable model can design for a specific dataset or narrative.

## Guiding First Principles

1. **Maximize Data-Ink & Structural Necessity (Tufte / Bertin)**: Every mark on the page must carry meaning. Strip chartjunk: no dark hero banners, KPI dashboard cards, colored callout boxes, drop shadows, zebra stripes, or top running headers. Prefer direct labels next to data over detached legends. Default to a **Chart → Prose → Table** hierarchy: use a vector chart when visual encoding reveals structure that prose cannot show at a glance (proportion, hierarchy, flow, distribution, trade-off, or decision boundary); keep pure 1:1 mappings and multi-dimensional exact lookups in clean hairline tables rather than decorative diagrams.
2. **Conclusion First, Editorial Flow (Minto)**: Lead sections with a clear, assertion-first framing so readers grasp the argument immediately. Use bold lead-in sentences (`<strong>...</strong>`) heavily in 1-page summaries (`mode-summary`) and sparingly in multi-page full reports (mainly for section openers or pivotal claims), keeping surrounding body paragraphs in calm, even-weight prose so long-form reading stays cohesive.
3. **Even Typographic Color & Single-Column Flow (Bringhurst / Butterick / W3C CLREQ)**: Text is text. Keep prose and cover metadata in a calm **single-column vertical flow** (`5.35in`, ~30–38 CJK chars/line), favoring continuous, well-paced prose paragraphs (5–8 lines) over fragmented bullet lists so the page reads like a published monograph rather than a slide outline; never force multi-column metadata grids or 4-column KPI strips. Preserve **even typographic color** across paragraphs (relying on `report.css` optical spacing and reserving font switches like `<code>` strictly for machine literals such as paths, commands, and flags). Charts are charts: frame them in the wide double warm mat (`6.84in`, `.figure-mat > .figure-canvas`). Always lead tables and charts with a brief framing paragraph, and keep table cells concise (1–2 lines).
4. **Clear, Idiomatic Prose (Zinsser)**: Clarity is half of visual elegance. Distill clunky jargon, literal translations, and internal slang into plain, accurate language (keep exact data definitions and original terms in parentheses only when needed). Respect **idiomatic native cadence**: write Chinese in natural short-sentence rhythm using periods, commas, colons, and parentheses rather than nested English em-dash clauses. Preserve verbatim wording only when the user explicitly asks not to edit the text.

## Visual Baseline (Restrained Defaults)

- **One accent hue**: Keep 95%+ of the page in near-black ink and warm neutrals. Use a single `--accent` hue (default terracotta `#C85F3C`; override `:root { --accent: ... }` for a company brand color).
- **Two formats**:
  - **Full Report (`mode-full`)**: Warm-stone cover → narrow-column prose + wide-frame charts + hairline tables → methodology & limitations endnote.
  - **1-Page Summary (`mode-summary`)**: Asymmetric 2-column executive brief (left bold-lead prose, right compact vector chart cards) fitting strictly on 1 page.

## Workflow (4 Steps)

### 1. Clarify Prose & Structure (Extract Facts, Discard Form)
- When refactoring an existing PDF, deck, or doc, **discard its original pages, tables, and multi-column layouts first**. Extract only the raw facts, numbers, and core claims, then design the narrative from scratch.
- Confirm whether the user wants a **1-page summary**, a **multi-page full report**, or **both**.
- Edit for clarity and narrative rhythm first: assertion-first paragraphs, concise scannable appendix tables, and an honest closing **调研口径与局限性说明** (never fabricate raw empirical logs).
- Use `.section-break` sparingly (typically only before appendices or major thematic shifts) so pages flow naturally without half-empty trailing pages.

### 2. Design Unified Vector Charts (Free-Form Inline SVG)
- **Let the data's core tension choose the form**: Before writing SVG, identify the single relationship worth revealing (flow, gap, distribution, composition, trade-off, or system structure) and pick the visual encoding that makes it unmistakable at a glance. Avoid falling back to plain bar charts out of habit when a sharper form tells the story faster.
- **Use Python freely for geometry**: Whenever curves, multi-dimensional layouts, proportional areas, or collision-free direct labels benefit from exact math, generate the SVG via a short Python script rather than hand-estimating coordinates.
- **Unify through visual grammar, not chart type**: Keep every figure cohesive via shared quiet surfaces and ink hierarchy: hairlines (`#EAE6DD`), subtle baselines (`#ABA69C`), muted annotations (`#7A766E`), a single `--accent` hue, and legible direct labels (keep small Latin/mono annotations at readable print sizes, ≥ 6.5pt). `.figure-canvas svg` and `.summary-card svg` inherit `--font-sans` automatically, so do **not** hardcode OS-specific font families (`PingFang SC`, `Microsoft YaHei`) inside inline SVG.

### 3. Assemble Self-Contained HTML with `styles/report.css`
- Inline `<skill_dir>/styles/report.css` so the HTML renders identically anywhere.
- **Chromium Footer Compatibility**: Headless Chrome does not reliably support CSS `string-set`. Set the subtle bottom-left running title directly inside a `<style>` block in `mode-full`:
  ```css
  @page { @bottom-left { content: "报告简称（年份）"; } }
  ```
- **Inline Code & Proper Nouns**: Use `<code>` / `.mono` (sized at `0.88em` in `report.css` to match CJK/Latin x-height) only for commands, paths, or config flags. Ordinary technical terms, queue names, or job names in headings and sans-serif tables read cleaner in the container's native font without introducing a third font family.
- Use `<table class="editorial">` for structured comparisons (generous column gutters, hairline rules only; add `class="group-end"` on `<tr>` to separate logical row groups cleanly). Keep `text-align: left` and `font-variant-numeric: lining-nums tabular-nums`.

### 4. Render & Visually Inspect (`scripts/render.py`)
Compile to PDF via local Chrome/Chromium/Edge and export page previews:

```bash
# Windows users can run `python` instead of `python3`
python3 <skill_dir>/scripts/render.py report.html -o report.pdf --preview
```

- **Mandatory visual check**: Inspect every rendered page PNG before delivering. Check for:
  1. Chart label overlap, clipping, tiny illegible Latin/mono text, or visual clutter
  2. Single-character widows on the last line of paragraphs/table cells, awkward mid-word line breaks in CJK headings and hyphenated proper nouns, or overly stretched lines in justified prose/lists caused by long English tokens or `<code>` paths wrapping to the next line
  3. Cramped table columns, awkward trailing pages, or `mode-summary` overflowing past 1 page
- Fix any defect, re-render, and confirm clean.

## Typography Note
`report.css` uses a unified cross-platform open-source font trio so macOS and Windows render identical glyph metrics and pagination: **`Source Han Serif SC VF`** (serif prose), **`HarmonyOS Sans` + `HarmonyOS Sans SC`** (Latin-first sans-serif for charts/tables/labels/footer), and **`IBM Plex Mono`** (inline code & paths), falling back gracefully to `Noto Sans SC` / `PingFang SC` / `SF Mono` / `Cascadia Mono` / `Microsoft YaHei`.

On macOS, install them once with:

```bash
brew install --cask font-source-han-serif-vf font-harmonyos-sans font-harmonyos-sans-sc font-ibm-plex-mono
```

For Windows download links and the "Install for all users" note, see `README.md`.
