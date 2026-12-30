---
name: clean-report
description: 'Create clean, restrained, big-tech editorial PDF reports, technical guides, and 1-page executive summaries using Typst native typesetting and standalone vector SVG visuals. Use when the user asks to write, structure, or typeset a research report, technical survey, onboarding guide, whitepaper, or 1-page briefing PDF (研报、调研报告、新手指南、技术汇报、白皮书、一页核心发现).'
---

# clean-report

Produce calm, high-trust editorial PDFs modeled on modern research lab publications, powered by **Typst native typesetting** (global optimized line breaking, CJK-Latin pairing, deterministic code/unit wrapping, ~200 ms compilation, compact pure-vector PDFs) paired with standalone Python-generated vector SVG visuals.

## Core Principles

1. **Editorial Breathing Room First**: Let natural page count follow the material. Give figures generous vertical air, keep prose in the calm centered `5.15in` reading column, and welcome natural pacing between airy chart pages and quieter text pages.
2. **One Figure, One Thesis, Full-Width Canvas**: Place each vector visual in its own full-width double-mat `#figure-block` (`6.72in`). Give distinct topics their own standalone canvas instead of squeezing them into cramped side-by-side panels. Gather detailed reference tables into a closing appendix via `#editorial-table(wide: true, compact: true, ...)`.
3. **Quiet, High-Trust Craft**: Ground 95%+ of each page in near-black ink and warm neutrals with one muted accent ramp (`accent`, `accent-dark`, `accent-soft`; default terracotta `#C85F3C`). Reserve numbering for sequential steps and inline `` `code` `` for machine literals. Write crisp idiomatic prose.
4. **Honest, Script-Computed Visuals**: Compute SVG coordinates deterministically from source data in Python, plot disclosed values directly, and mark estimates transparently (`*` or hollow markers).
5. **Start From Verified Examples & Inspect Visually**: Mirror [`examples/full.typ`](examples/full.typ) or [`examples/summary.typ`](examples/summary.typ), compile through `scripts/render.py --preview`, check diagnostics, and visually inspect every rendered `preview/page_*.png`.

## Two Formats

- **Full Report (`mode: "full"`, default)**: Warm-stone full-bleed `#cover(...)` → centered `5.15in` serif prose and standalone `6.72in` double-mat SVGs → optional `6.80in` compact appendix tables and `#end-note`. See `examples/full.typ`.
- **1-Page Summary (`mode: "summary"`)**: Asymmetric 2-column executive brief with a **hard 1-page assertion** (fails compilation if content overflows page 1). Keep to 2–3 `#summary-row`s, ~70–110 Chinese chars per row, header ≤ 2 lines, and landscape SVGs. See `examples/summary.typ`.

## Workflow

### 1. Frame Thesis & Visual Plan
- Extract verified facts and numbers first; use a vector chart for patterns/trends and a hairline table for exact multi-column lookups.
- Anchor on the user's thesis and decision focus; tuck secondary reference inventories into notes or a compact appendix.

### 2. Generate Honest Standalone Vector SVGs
- Emit `.svg` files (`viewBox="0 0 640 H"`) from Python with explicit hex colors and font stack (Typst/usvg ignores CSS `var(--...)` and does not inherit document fonts into `<svg>`):
  ```xml
  font-family="HarmonyOS Sans, HarmonyOS Sans SC, PingFang SC, Microsoft YaHei, sans-serif"
  ```
- Keep visual grammar cohesive: `#E6E2D8` hairlines, `#7C7870` muted annotations, `#FBFBF6` ivory canvas (with solid backing pills wherever text crosses a reference line), and generous label separation.

### 3. Assemble Clean Typst Document (`report.typ`)
Import the offline package bundled with this skill (resolved automatically by `scripts/render.py` via `--package-path`):
```typst
#import "@local/clean-report:1.0.0": *

#show: report.with(
  title: "报告完整标题",
  running-title: "报告简称", // optional; defaults to title
  // accent: rgb("#C85F3C"), accent-dark: rgb("#9E3E22"), accent-soft: rgb("#E5B7A3"),
  // justify: true,
  // mode: "full",           // "full" or "summary"
)
```
**Key Primitives & Contracts**:
- `#cover(org:, title:, subtitle:, meta: (...), mark: auto)`: keep title ≤ 3 lines (use `#linebreak()` for intentional breaks).
- `== 二级章节`, `=== 三级小节`, `#callout(title:, accent:, accent-dark:)[...]`, `#formula[...]`, `#figure-block(caption:)[#image("fig1.svg", width: 100%)]`, `#wide-block[...]`, `#end-note(title:, wide: false)[...]`, `#qty("1,024.5", "MB")`.
- `#editorial-table(title:, note:, columns:, align:, wide: false, compact: false, breakable: false, group-ends: (), header: (...), ..rows)`: pass rows as tuples `([A], [B])` (or flat cells divisible by column count); use `fr` units (e.g. `(1.4fr, 1fr, 1fr)`) so the table spans the full container width; set `breakable: true` for long tables; omit `header` for headerless tables.
- Summary mode: `#summary-header(org:, title:, subtitle:)`, `#summary-row(prose: [], card-title:, card-note:)[#image("card.svg", width: 100%)]`, `#summary-footer(left:, right:)`.

**Typst CJK Writing Habits**:
- Write **each Chinese paragraph on a single source line** (hard `Enter` inside a CJK paragraph becomes a space in Typst).
- Escape literal `$` and `#` outside code/math (`\$`, `\#`).
- Do **not** place unbreakable tokens longer than ~35 ASCII chars inside narrow summary columns or table cells—move long literals to a fenced code block or appendix.
- Let `lib.typ` handle `cjk-latin-spacing: auto`, `features: (chws: 1)`, unit/ordinal binding, and semantic breaks inside long inline `` `code` `` (`> 18` chars, never breaking on `-`).

### 4. Render, Check Diagnostics & Visually Inspect
```bash
# Windows users can run `python` instead of `python3`
python3 <skill_dir>/scripts/render.py report.typ -o report.pdf --preview
```
- `render.py` refuses to overwrite `.typ` / non-`.pdf` files, exports PNGs safely via a temp dir, runs native Typst `--deps` SVG lint, and invokes optional `scripts/audit.py` if `pypdfium2` + `pdfminer.six` are installed locally (`AUDIT SKIPPED` otherwise — never downloads packages implicitly).
- Review output: compile time, PDF size, SVG warnings, `Chars/page`, `OVERFLOW`, `PARAGRAPH_UNDERFILL`, `SHORT_LINE`, `SHORT_LAST_LINE`, `SPLIT_UNIT`, `\ufffe`, `\u200b`, and visually inspect every `preview/page_*.png`.

## Typography Note
`lib.typ` pairs Latin editorial serif **`Charter`** (macOS built-in; falls back to Typst-bundled **`Libertinus Serif`** on Windows/Linux) with **`Source Han Serif SC`** for prose, **`HarmonyOS Sans` + `HarmonyOS Sans SC`** for UI/charts/tables, and **`IBM Plex Mono`** for code/formulas. See `README.md` for installation details.
