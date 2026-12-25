---
name: clean-report
description: 'Create clean, restrained, big-tech editorial PDF reports, technical guides, and 1-page executive summaries using HTML/CSS, varied vector SVG visuals, and Headless Chrome (Skia/PDF). Use when the user asks to write, structure, or typeset a research report, technical survey, onboarding guide, whitepaper, or 1-page briefing PDF (研报、调研报告、新手指南、技术汇报、白皮书、一页核心发现).'
---

# clean-report

Produce calm, high-trust editorial PDFs modeled on modern research lab publications, pairing layered design tokens, generous whitespace, single-topic vector visuals, and a verified Chromium rendering loop.

## Core Principles

1. **Editorial Breathing Room First**: Let natural page count follow the material. Give figures generous vertical air, keep prose in a calm single reading column (`~5.15in`), and welcome natural pacing between airy chart pages and quieter text pages.
2. **One Figure, One Thesis, Full-Width Canvas**: Place each vector visual in its own full-width double mat (`6.72in`) with comfortable vertical proportion (~35%–50% of page height) so bars, curves, and direct labels read effortlessly at a glance. Give distinct topics or encodings their own standalone canvas instead of squeezing them into small side-by-side panels—let the report take an extra page when needed so key figures never shrink or crowd. Keep the main flow narrative-first, and gather detailed raw reference tables into a compact closing appendix when readers need exact lookups.
3. **Quiet, High-Trust Craft**: Ground 95%+ of each page in near-black ink and warm neutrals with one muted accent chosen for the subject (`--accent`; default terracotta `#C85F3C`). Let typography, weight, and spacing carry hierarchy cleanly, reserving numbering for genuinely sequential steps and `<code>` for machine literals. Write prose in natural idiomatic cadence (for Chinese, favor crisp short sentences with periods, commas, colons, and parentheses rather than nested dash clauses).
4. **Honest, Script-Computed Visuals**: Compute SVG coordinates deterministically from source data in Python, plot disclosed values directly, mark estimates or visual readings transparently (e.g., `*` or hollow markers), and choose baselines that represent the true scale of change.
5. **Token-First Styling & Visual Verification**: Inline `styles/report.css` and adapt semantic CSS variables (`--accent`, `--measure-*`, spacing) cleanly for the subject. Use natural flow pagination with `break-inside: avoid`, render through `scripts/render.py --preview` with installed system fonts, and visually inspect the rendered PNGs before delivery.

## Two Formats

- **Full Report (`mode-full`)**: Warm-stone cover with a crisp title, single accent rule, and concise thesis subtitle → narrow-column serif prose and standalone full-width double-mat vector visuals → optional compact appendix tables and an honest closing scope note.
- **1-Page Summary (`mode-summary`)**: Asymmetric 2-column executive brief (left bold-lead prose, right compact vector visual cards) tuned to fit comfortably on 1 page.

## Workflow

### 1. Frame Thesis & Visual Plan
- When refactoring raw notes or an existing draft, extract verified facts and numbers first and design the visual hierarchy fresh: use a vector chart when visual encoding reveals structure at a glance, and use hairline tables for exact multi-column lookups.
- Anchor on the user's stated thesis and decision focus (or distill one clear thesis when none is given): devote main-body prose and standalone figures only to points that advance it, tucking secondary metrics and reference inventories into notes or a compact appendix.
- Outline each section's takeaway and assign each figure one clear question with an encoding that fits its data shape (e.g., log bar, slope/anchor plot, 100% stacked column, grouped horizontal bar with semantic axis ends, boxed-legend grouped bar, or system diagram).

### 2. Generate Honest Full-Width Vector Visuals
- Write a short Python script to emit crisp inline `<svg viewBox="0 0 640 H">` visuals inside `.figure-block > .figure-mat > .figure-canvas`, sized generously enough that labels and data points read effortlessly without shrinking into cramped sub-panels.
- Keep visual grammar cohesive across figures: `#E6E2D8` hairlines, `#7C7870` muted annotations, inherited `var(--font-sans)`, generous label separation, and solid `#FBFBF6` backing pills wherever text crosses a reference line.

### 3. Assemble Token-Styled HTML (`styles/report.css`)
- Inline `<skill_dir>/styles/report.css` so the HTML is fully self-contained.
- Define the running footer directly in `<style>` for `mode-full` (Headless Chrome reads `@page` margin boxes directly):
  ```css
  @page { @bottom-left { content: "报告简称"; } }
  ```
- Tune the theme through `:root` tokens (`--accent`, `--accent-dark`, `--accent-soft`, `--measure-prose`, `--measure-figure`), sticking to the built-in primitive classes: `.cover-rule`, `h2.section-title` (add `.first-on-page` at page tops; `.prose h2` is also styled), `.prose` / `.prose-col` (including `h3`, `ul`, `ol`), `.callout` (or `.prose blockquote`), `.figure-block`, `.formula`, `.wide-col` (full-width appendix/table column), `.table-block` (atomic keep-together wrapper for title + table + note), `.table-title`, `table.hairline` / `table.editorial` (add `.compact` for dense appendices, `td.col-name` for sticky labels, `tr.group-end` for logical row groups), `.table-note`, and `.end-note` (add `.wide` inside/matching `.wide-col`).
- Keep short URLs wrapped in `white-space: nowrap` to preserve clean copy-paste extraction, and close with an honest methodology and scope note.

### 4. Render, Check Diagnostics & Visually Inspect
```bash
# Windows users can run `python` instead of `python3`
python3 <skill_dir>/scripts/render.py report.html -o report.pdf --preview
```
- `render.py` automatically runs number/unit and Chinese ordinal binding plus the vendored Good Rag line-breaking engine on a temporary HTML copy before printing—do **not** manually insert `&nbsp;` or `<wbr>` in prose just to chase line breaks (add `data-good-rag="off"` on a container or pass `--no-good-rag` only if a tight layout such as a 1-page summary overflows or needs raw browser wrapping).
- Review script output first: page count, per-page character distribution, sparse body page alerts (`< 100` chars), PDF text-layer integrity (`\ufffe` glyph check), Good Rag application summary, `--preview` typography warnings (`BAD_RAG` / `WIDOW` / `SPLIT_UNIT`), and layout alignment checks (`TABLE_MISALIGN` / `CALLOUT_MISALIGN`).
- Visually inspect rendered `preview/page_*.png` files for breathing room, chart proportions, label clarity, and clean pagination breaks—confirming key figures feel generous (splitting cramped multi-panel charts into standalone figures and letting page count adjust naturally), then re-verify updated pages.

## Typography Note
`styles/report.css` binds installed cross-platform open-source system fonts: **`Source Han Serif SC VF`** (prose), **`HarmonyOS Sans` + `HarmonyOS Sans SC`** (charts/tables/footer), and **`IBM Plex Mono`** (inline code/formulas), with clean system fallbacks. For macOS/Windows installation instructions, see `README.md`.
