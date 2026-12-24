# clean-report Design Reference (Iteration Only)

> **Scope note:** This file is **strictly for developing and iterating on the `clean-report` skill itself** across machines or future models. Normal PDF generation reads only `SKILL.md`, `styles/report.css`, and `scripts/render.py`.

## North-Star Reference Publications

- **Full Report (22 pages, Letter `612×792pt`)**: *Evidence from scaling agents at Anthropic* (The Anthropic Institute, 2026-12-15)
  https://assets.claude.com/0cc541ea7ca88ae952caee54060fba473d45947d.pdf
- **1-Page Summary (Letter)**:
  https://assets.claude.com/cf59910693c2c7a052a0ba62959907ca1ec2fcc3.pdf

## Empirical Visual & Rhythm Benchmarks

Measured directly from the official 22-page PDF (rendered by Chromium `Skia/PDF`):

- **Density rhythm**: Chart-heavy pages carry roughly **470–654 English non-whitespace chars** (~180–260 Chinese chars equivalent); prose-heavy pages carry **~1,800–2,080 English chars** (~700–800 Chinese chars equivalent). Wide page-to-page variation (>120%) is a feature of calm editorial pacing.
- **Cover anatomy**: Full-bleed warm stone (`#ECEBE4`), minimalist mark, organization line, generous serif title, single terracotta hairline rule, concise subtitle, and muted attribution at the foot.
- **Interior rhythm**: Pure white paper, single narrow serif column (`~5.15in`), quiet bottom footer (left short title, right page number). Each figure sits alone inside a full-width sage-oatmeal outer mat (`#E5E6DC`) and warm ivory inner canvas (`#FBFBF6`), spanning roughly **35%–55% of page height**.
- **Chart grammar**: One clear question per figure, direct end/segment labels, semantic explanations at axis ends (e.g., `0` vs `1`), boxed two-line legends when encoding conceptual categories, and restrained warm-neutral + single-accent ramps.

## Engineering Pitfalls Observed in Local Ablations (`pdf-lab/`)

1. **PDF `/ToUnicode` compatibility (`\ufffe`)**: Binding local `@font-face` variable TTFs via Playwright Chromium (`m139`) caused older PDFium extractors (`pypdfium2 5.6.0`) to emit `1,897` `\ufffe` characters (dropping digits/punctuation), though newer PDFium (`5.15.2`) recovered them. Routing through `scripts/render.py` (system Chrome `Skia/PDF`) with installed system font names stays cleanly readable across PDF viewers and extractors.
2. **Variable serif `Type3` PDF bloat**: Using `Source Han Serif SC VF` for full body prose causes Chrome `Skia/PDF` to emit ~250–480 `Type3` font subsets (~2.3–3.9 MB for an 8–10 page report), whereas static sans body text keeps PDFs around ~825 KB (`Type3` < 60). Note also that `font-weight: 600` on VF serif can render subtly on Windows; prefer `700` for clear lead-in emphasis.
3. **CSS `string-set` in Headless Chrome**: Chromium ignores CSS `string-set` in `@page` margin boxes; define the short running title directly in `@page { @bottom-left { content: "..."; } }`.
4. **Over-constrained stylesheets backfire**: A rigid 671-line stylesheet forced an 8-chart survey to 11 pages and triggered 127 lines of inline CSS overrides. Layered tokens + minimal primitives keep styles clean and adaptable.
5. **Hyphenated URLs & soft breaks**: Soft-breaking URLs inside `<code>` at line boundaries can emit a stray `\ufffe`; wrapping short URLs in `white-space: nowrap` keeps text extraction spotless.
6. **Cramped dual panels under implicit page budgets (`2026-12-22`)**: Packing two unrelated charts or coordinate systems into one `640px`-wide canvas shrinks labels and degrades readability. Lightly nudging models to give distinct visuals their own standalone canvas and allow extra pages works better than hard-coding pixel floors or locking rhythm tokens.
7. **Warm-stone cover code pills & subtitle wrapping (`2026-12-22`)**: Solid `code` chips (`#F4F2EC`) appear brighter than `--cover-bg` (`#ECEBE4`) and read like white patches on warm-stone surfaces. Global `code, .mono` now uses translucent ink (`rgba(28, 27, 25, 0.06)`) so it adapts uniformly across `--paper`, `.cover`, `.summary-header`, and `.summary-card` without surface-specific overrides. Long machine table names inside Chinese cover subtitles also split words awkwardly and create trailing orphan characters—keep cover subtitles thesis-focused while placing identifiers in `.cover-meta`, and apply `text-wrap: pretty; line-break: strict;` to `.cover-subtitle` and `.summary-prose` to reduce orphan lines.
8. **Justified prose rivers in narrow mixed CJK/code columns (`2026-12-22`)**: In Chrome's greedy line-breaker, `text-align: justify` pushes unbreakable `snake_case` tokens (e.g., `behavior_type=1`) onto the next line and stretches the preceding Chinese line into glaring gaps, tempting models to rewrite prose purely to dodge bad spacing. `v0.4.3` defaults `.prose p` and `.prose li` to `text-align: left; text-wrap: pretty;` (keeping CLREQ optical spacing and `line-break: strict`, aligned with Tufte/Butterick/Anthropic narrow-column practice); pure-Chinese narrative docs can opt into `text-align: justify` per report.
9. **Complementary rag balancing & deterministic unit binding in `render.py` (`2026-12-24`)**: In a 3-way ablation (`Baseline` vs pure HTML/CSS rules vs vendored Good Rag engine `https://github.com/jeanxcrj/good-rag`), `text-wrap: balance` split Chinese words (e.g., `标 / 识符`) on short subtitles and `<wbr>` broke `<code>` chips (and stranded a leading `/` if applied naively). In contrast, the unmodified Good Rag engine (MIT, `scripts/vendor/goodrag-engine.mjs`, injected temporarily at render time with `--virtual-time-budget=5000`) kept all `<code>` identifiers intact while flattening `p-snake` (`7.71em → 1.00em`), `p-path` (`2.00em → 1.00em`), and pure-Chinese widows (`8.3% → 19.5%`) with `\ufffe = 0`. Its one blind spot was spaced Latin units (`128 ms`) and Chinese ordinals (`第 2 阶段`), which deterministic HTML-parser binding (`&nbsp;` / `.nowrap`) locks cleanly. `v0.5.0` moves both steps—plus the read-only `BAD_RAG`/`WIDOW`/`SPLIT_UNIT` audit under `--preview`—into `scripts/render.py` by default (`--no-good-rag` opts out), keeping source HTML clean and prompt instructions minimal.
