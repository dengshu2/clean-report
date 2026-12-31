# clean-report Design Reference (Iteration Only)

> **Scope note:** This file is **strictly for developing and iterating on the `clean-report` skill itself** across machines or future models. Normal PDF generation reads only `SKILL.md`, `examples/`, `packages/local/clean-report/1.0.0/lib.typ`, and `scripts/render.py`.

## North-Star Reference Publications

- **Full Report (22 pages, Letter `612×792pt`)**: *Evidence from scaling agents at Anthropic* (The Anthropic Institute, 2026-12-15)
  https://assets.claude.com/0cc541ea7ca88ae952caee54060fba473d45947d.pdf
- **1-Page Summary (Letter)**:
  https://assets.claude.com/cf59910693c2c7a052caee54060fba473d45947d.pdf

## Empirical Visual & Rhythm Benchmarks

- **Density rhythm**: Chart-heavy pages carry roughly **470–654 English non-whitespace chars** (~180–260 Chinese chars equivalent); prose-heavy pages carry **~1,800–2,080 English chars** (~700–800 Chinese chars equivalent).
- **Cover anatomy**: Full-bleed warm stone (`#ECEBE4`), minimalist mark, organization line, generous serif title, single terracotta hairline rule, concise subtitle, and muted attribution at the foot.
- **Interior rhythm**: Pure white paper, single narrow serif column (`5.15in`), quiet bottom footer (`6.80in` span: left short title, right page number). Each figure sits alone inside a full-width sage-oatmeal outer mat (`#E5E6DC`) and warm ivory inner canvas (`#FBFBF6`).

## Migration Archive: Chrome HTML/CSS (v0.2–v0.5.1) → Typst Native (v1.0.0)

### Empirical Benchmark: Real 9-Page Report (`data-engineer-career-2027`, `2026-12-30`)
| Metric | v0.5.1 (Chrome + Good Rag) | v1.0.0 (Typst 0.15.1 Native) |
| :--- | :---: | :---: |
| Page count | 9 pages | **9 pages** |
| Compile speed | ~2–3 s | **~212 ms** (**10×+ faster**) |
| PDF size | 1,876 KB (1.8 MB) | **651.5 KB** (**65% smaller**) |
| Prose audit | Orphan line at P6 top; Good Rag shrink | **0 warnings** (18/18 multi-line paras OK) |
| `\ufffe` / `\u200b` / `SPLIT_UNIT` | — | **0 / 0 / 0** |

## Typst 0.15.1 Engineering Notes Verified Locally

1. **Zero-stretch, zero-pollution breakable inline code**:
   - `sym.zws` emits `\u200b` into `pypdfium2` text extraction.
   - `highlight(...) + h(0pt)` does not trigger breaks in Typst 0.15.1.
   - `highlight(...) + text(size: 0pt)[ ]` breaks cleanly with zero `\u200b`, but allows Typst to stretch joints under `justify: true`.
   - **Final winner**: consecutive semantic `box(...)` segments (`0.88em`, single unified helper for short, delimiter-less, and breakable tokens). Never breaks on `-` (prevents `datafusion-ext\ufffeplans`), never stretches inside `justify: true`, and emits **zero `\u200b` / `\ufffe` / stray spaces**.
2. **Typst `em` scoping inside `par(leading: ...)`**:
   - Always place `set text(size: ...)` **before** `set par(leading: ...)` inside the same scope block so `em` resolves against the target font size rather than outer `10.3pt`.
3. **Exact baseline calibration (`18.54pt`)**:
   - Typst's `par.leading` is the inter-line gap between line boxes. With `Charter` + `Source Han Serif SC`, `leading: 0.82em` / `spacing: 1.52em` yields `18.54pt` intra-paragraph baselines, `25.75–26.99pt` paragraph gaps, and `24.75pt` `h2 → body` spacing.
4. **Latin-first editorial serif pairing (`covers: "latin-in-cjk"`)**:
   - `Georgia` was rejected for default oldstyle figures (`P0` renders like `Po`).
   - **`Charter`** (macOS built-in) + **`Libertinus Serif`** (bundled with Typst across OSes) both provide crisp lining numerals; `Source Han Serif SC` handles CJK (`~/Library/Fonts/SourceHanSerif-VF.otf.ttc` renders 400/600/700 cleanly with zero tofu on macOS).
   - **Windows variable TTF pitfall**: `SourceHanSerifSC-VF.ttf` (used in v0.x Chrome builds) renders CJK prose as tofu boxes under Typst 0.15 on Windows while still passing text-layer extraction. Always uninstall `SourceHanSerifSC-VF.ttf` and install the static OpenType weights (`SourceHanSerifSC-{Regular,Medium,SemiBold,Bold}.otf`).
5. **CJK unit binding & regex edge cases**:
   - Omit trailing `\b` after CJK units because Unicode regex treats adjacent CJK chars as `\w`. Use `#qty(value, unit)` for critical values where absolute guarantees matter.
6. **v1.0.0 Review Hardening (`pi gpt-6.3-astra` + self-audit)**:
   - Separated optional `scripts/audit.py` from `scripts/render.py` with explicit 3-state reporting (`OK` / `SKIPPED` / `FAILED`) and removed implicit `uv` network installs.
   - Replaced source-regex SVG scanning with Typst native `--deps --deps-format json` post-compile lint.
   - Enforced output overwrite protection (`P0-01`) and temp-dir safe PNG preview publishing (`P0-02`).
   - Added hard 1-page `assert` in `mode: "summary"`, `editorial-table` column/row validation + headerless support, and minimal `examples/` templates.
