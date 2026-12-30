// clean-report v1.0.0 — Layered Design System Tokens & Editorial Primitives (Typst Native)

// ========================== L1 / L2: SEMANTIC TOKENS ==========================

#let palette = (
  paper: rgb("#FFFFFF"),
  cover-bg: rgb("#ECEBE4"),
  mat-bg: rgb("#E5E6DC"),
  canvas-bg: rgb("#FBFBF6"),
  callout-bg: rgb("#F6F5F0"),
  ink: rgb("#1C1B19"),
  ink-strong: rgb("#141311"),
  ink-2: rgb("#4E4C47"),
  ink-muted: rgb("#7C7870"),
  rule: rgb("#DDD9CE"),
  rule-strong: rgb("#C8C3B6"),
  rule-group: rgb("#CFCAC0"),
  code-bg: rgb(28, 27, 25, 15),
  // Default single accent ramp (override via report(..., accent:, accent-dark:, accent-soft:))
  accent: rgb("#C85F3C"),
  accent-dark: rgb("#9E3E22"),
  accent-soft: rgb("#E5B7A3"),
)

#let fonts = (
  // Latin-first editorial serif stack (covers: "latin-in-cjk" ensures crisp Latin glyphs
  // and lining numerals; Charter is macOS built-in, Libertinus Serif ships with Typst everywhere).
  serif: (
    (name: "Charter", covers: "latin-in-cjk"),
    (name: "Libertinus Serif", covers: "latin-in-cjk"),
    "Source Han Serif SC",
    "Noto Serif CJK SC",
    "Songti SC",
    "STSong",
    "SimSun",
  ),
  sans: ("HarmonyOS Sans", "HarmonyOS Sans SC", "Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei"),
  mono: ("IBM Plex Mono", "SF Mono", "Cascadia Mono", "Menlo", "Consolas", "HarmonyOS Sans SC"),
)

#let measures = (
  page-w: 8.5in,
  page-h: 11in,
  prose: 5.15in,
  figure: 6.72in,
  wide: 6.80in,
  margin-top: 0.78in,
  margin-bottom: 0.84in,
  margin-side-prose: 1.675in, // (8.5 - 5.15) / 2
  margin-side-wide: 0.85in,   // (8.5 - 6.80) / 2
  body-size: 10.3pt,
  body-leading: 0.82em,       // ~18.5pt baseline-to-baseline with Charter+SourceHanSerif (~1.80x)
  par-spacing: 1.52em,        // ~25.5-26.5pt paragraph-to-paragraph baseline rhythm
)

// Theme state so primitives inherit report() overrides automatically
#let _theme = state("clean-report-theme", (
  accent: palette.accent,
  accent-dark: palette.accent-dark,
  accent-soft: palette.accent-soft,
  running-title: "",
))

// Guard state so unit/ordinal regex rules never mutate fenced code blocks
#let _in-raw = state("clean-report-in-raw", false)

// ========================== INTERNAL HELPERS ==========================

#let _is-ident-start(ch) = ch.match(regex("[A-Za-z_]")) != none

// Compute semantic soft-break offsets for long inline code (>18 chars).
// Break AFTER: "::", "." (before [A-Za-z_]), "/", "=", "(", and "_" (only inside segments > 12 chars).
// NEVER break at hyphen "-" to keep identifiers clean and copy-safe.
#let _semantic-code-cuts(s) = {
  let chars = s.clusters()
  let n = chars.len()
  if n <= 18 { return () }

  let cuts = ()
  let i = 0
  while i < n {
    if i + 1 < n and chars.at(i) == ":" and chars.at(i + 1) == ":" {
      let cut = i + 2
      if cut >= 3 and cut <= n - 3 { cuts.push(cut) }
      i += 2
      continue
    }
    let ch = chars.at(i)
    if ch == "." and i + 1 < n and _is-ident-start(chars.at(i + 1)) {
      let cut = i + 1
      if cut >= 3 and cut <= n - 3 { cuts.push(cut) }
    } else if ch == "/" or ch == "=" or ch == "(" {
      let cut = i + 1
      if cut >= 3 and cut <= n - 3 { cuts.push(cut) }
    }
    i += 1
  }

  // Secondary fallback: '_' only when a segment between primary breaks exceeds 12 chars
  let bounds = (0,) + cuts + (n,)
  let extra = ()
  for idx in range(bounds.len() - 1) {
    let seg-start = bounds.at(idx)
    let seg-end = bounds.at(idx + 1)
    if seg-end - seg-start > 12 {
      for j in range(seg-start, seg-end) {
        if chars.at(j) == "_" {
          let cut = j + 1
          if cut >= 3 and cut <= n - 3 and (cut - seg-start) >= 3 and (seg-end - cut) >= 3 {
            extra.push(cut)
          }
        }
      }
    }
  }

  let uniq = ()
  for c in (cuts + extra).sorted() {
    if uniq.len() == 0 or uniq.last() != c { uniq.push(c) }
  }
  uniq
}

// Single unified renderer for both atomic (<=18 chars or delimiter-less) and breakable inline code.
// Adjacent atomic box() segments break cleanly at semantic delimiters (never on "-"),
// NEVER stretch inner spacing under justify: true, and emit ZERO \u200b / \ufffe / stray spaces.
#let _render-inline-code(s) = {
  let chars = s.clusters()
  let n = chars.len()
  let cuts = if n <= 18 { () } else { _semantic-code-cuts(s) }
  let bounds = (0,) + cuts + (n,)
  let count = bounds.len() - 1
  for i in range(count) {
    let seg = chars.slice(bounds.at(i), bounds.at(i + 1)).join()
    box(
      fill: palette.code-bg,
      inset: (
        left: if i == 0 { 2.2pt } else { 0pt },
        right: if i == count - 1 { 2.2pt } else { 0pt },
        y: 0pt,
      ),
      outset: (y: 1.8pt),
      radius: (
        left: if i == 0 { 2pt } else { 0pt },
        right: if i == count - 1 { 2pt } else { 0pt },
      ),
      text(font: fonts.mono, size: 0.88em, fill: palette.ink, hyphenate: false, seg),
    )
  }
}

// Explicit atomic quantity helper for critical numbers/units in prose or tables
#let qty(value, unit) = box[#value #unit]

// Default minimalist brand mark (3 ascending bars echoing editorial analytics reports)
#let _default-mark(accent) = {
  box(
    width: 34pt,
    height: 34pt,
    radius: 5pt,
    stroke: 1.4pt + palette.ink-strong,
    fill: palette.cover-bg,
    place(
      center + bottom,
      dy: -6.5pt,
      stack(
        dir: ltr,
        spacing: 3.5pt,
        align(bottom, rect(width: 4.5pt, height: 7pt, fill: palette.ink-strong, radius: 0.8pt)),
        align(bottom, rect(width: 4.5pt, height: 12pt, fill: palette.ink-strong, radius: 0.8pt)),
        align(bottom, rect(width: 4.5pt, height: 18pt, fill: accent, radius: 0.8pt)),
      ),
    ),
  )
}

// ========================== CORE DOCUMENT SETUP ==========================

#let report(
  title: "",
  running-title: none,
  accent: palette.accent,
  accent-dark: palette.accent-dark,
  accent-soft: palette.accent-soft,
  justify: true,
  mode: "full",
  body,
) = {
  assert(
    mode in ("full", "summary"),
    message: "clean-report: mode must be \"full\" or \"summary\".",
  )

  let rt = if running-title != none { running-title } else { title }

  set document(title: title)
  _theme.update((
    accent: accent,
    accent-dark: accent-dark,
    accent-soft: accent-soft,
    running-title: rt,
  ))

  // Shared typography & safety rules across BOTH full and summary modes
  set text(
    font: fonts.serif,
    size: if mode == "summary" { 9.1pt } else { measures.body-size },
    fill: palette.ink,
    lang: "zh",
    region: "cn",
    cjk-latin-spacing: auto,
    features: (chws: 1),
    kerning: true,
    ligatures: true,
    hyphenate: false,
    number-type: "lining",
    number-width: "tabular",
  )

  set par(
    justify: justify,
    leading: if mode == "summary" { 0.82em } else { measures.body-leading },
    spacing: if mode == "summary" { 1.05em } else { measures.par-spacing },
    linebreaks: "optimized",
    justification-limits: (
      spacing: (min: 80%, max: 135%),
      tracking: (min: -0.01em, max: 0.025em),
    ),
  )

  show strong: set text(weight: 700, fill: palette.ink-strong)

  // Inline code: semantic soft breaks for >18 chars, atomic pill otherwise
  show raw.where(block: false): it => _render-inline-code(it.text)

  // Fenced code blocks (guarded so unit/ordinal regex rules never mutate code)
  show raw.where(block: true): it => block(
    width: 100%,
    above: 14pt,
    below: 16pt,
    fill: palette.callout-bg,
    stroke: 0.6pt + palette.rule,
    inset: (x: 14pt, y: 12pt),
    radius: 4pt,
    breakable: true,
    {
      _in-raw.update(true)
      text(font: fonts.mono, size: 8.2pt, fill: palette.ink, {
        set par(justify: false, leading: 0.75em, spacing: 0pt)
        it
      })
      _in-raw.update(false)
    },
  )

  // Deterministic Chinese ordinal & spaced number+unit binding (shared across modes).
  // Omit trailing \b after CJK units because Unicode regex treats adjacent CJK chars as \w.
  show regex("第\s*\d+\s*(?:步|阶段|章|节|项|条|页|天|周|月|年|次)"): it => context {
    if _in-raw.get() { it } else { box(it.text) }
  }
  show regex("(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s+(?:ms|KB|MB|GB|TB|KiB|MiB|GiB|TiB|vCPU|%|‰|秒|分|时|天|周|月|年|米|倍|个|次|元|万|亿|条|项|页|行|步|阶段)"): it => context {
    if _in-raw.get() { it } else { box(it.text) }
  }
  show regex("(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s+s\b"): it => context {
    if _in-raw.get() { it } else { box(it.text) }
  }

  if mode == "summary" {
    set page(
      paper: "us-letter",
      margin: 0pt,
      fill: palette.paper,
    )
    body
    context {
      assert(
        counter(page).final().first() == 1,
        message: "clean-report summary mode must fit on exactly 1 page; tighten prose or reduce chart height.",
      )
    }
    return
  }

  // Full Editorial Report Mode (single 5.15in reading column centered on US Letter)
  set page(
    paper: "us-letter",
    margin: (
      top: measures.margin-top,
      bottom: measures.margin-bottom,
      left: measures.margin-side-prose,
      right: measures.margin-side-prose,
    ),
    fill: palette.paper,
    footer-descent: 0.34in,
    footer: context {
      let t = _theme.get()
      pad(
        x: -(measures.margin-side-prose - measures.margin-side-wide),
        grid(
          columns: (1fr, auto),
          align: (left, right),
          text(
            font: fonts.sans,
            size: 7.8pt,
            fill: palette.ink-muted,
            tracking: 0.01em,
            t.running-title,
          ),
          text(
            font: fonts.sans,
            size: 7.8pt,
            fill: palette.ink-muted,
            number-type: "lining",
            number-width: "tabular",
            [#counter(page).display()],
          ),
        ),
      )
    },
  )

  set list(indent: 1.0em, body-indent: 0.55em, spacing: 9pt)
  set enum(indent: 1.0em, body-indent: 0.55em, spacing: 9pt)

  // Section headings (sticky: true prevents orphaned headings at page bottoms)
  show heading.where(level: 1): it => block(
    above: 26pt,
    below: 14pt,
    sticky: true,
    text(
      font: fonts.serif,
      size: 16.5pt,
      weight: 600,
      fill: palette.ink-strong,
      tracking: -0.01em,
      it.body,
    ),
  )

  show heading.where(level: 2): it => block(
    above: 26pt,
    below: 14pt,
    sticky: true,
    text(
      font: fonts.serif,
      size: 15.2pt,
      weight: 600,
      fill: palette.ink-strong,
      tracking: -0.01em,
      it.body,
    ),
  )

  show heading.where(level: 3): it => block(
    above: 20pt,
    below: 10pt,
    sticky: true,
    text(
      font: fonts.sans,
      size: 9.8pt,
      weight: 600,
      fill: palette.ink-strong,
      it.body,
    ),
  )

  body
}

// ========================== L3: FULL REPORT PRIMITIVES ==========================

// Minimal warm-stone full-bleed cover (reserves page 1; interior starts on page 2)
#let cover(
  org: none,
  title: [],
  subtitle: none,
  meta: (),
  mark: auto,
  accent: auto,
) = {
  page(
    paper: "us-letter",
    margin: 0pt,
    fill: palette.cover-bg,
    footer: none,
  )[
    #context {
      let ac = if accent == auto { _theme.get().accent } else { accent }
      block(
        width: 100%,
        height: 100%,
        inset: (top: 1.05in, bottom: 0.92in, left: 0.95in, right: 0.95in),
        {
          // Top mark + org label
          stack(
            dir: ttb,
            spacing: 12pt,
            if mark == auto { _default-mark(ac) } else if mark != none { mark },
            if org != none {
              text(
                font: fonts.sans,
                size: 10pt,
                weight: 600,
                tracking: 0.03em,
                fill: palette.ink-2,
                org,
              )
            },
          )

          v(1fr)

          // Centerpiece title + accent rule + thesis subtitle
          block(
            width: 100%,
            {
              {
                set text(
                  font: fonts.serif,
                  size: 32pt,
                  weight: 400,
                  fill: palette.ink-strong,
                  tracking: -0.015em,
                )
                set par(justify: false, leading: 0.48em, spacing: 0pt)
                title
              }
              v(24pt)
              line(length: 48pt, stroke: 1.8pt + ac)
              if subtitle != none {
                v(22pt)
                block(
                  width: 5.25in,
                  {
                    set text(
                      font: fonts.serif,
                      size: 12.6pt,
                      fill: palette.ink-2,
                    )
                    set par(justify: false, leading: 0.72em, spacing: 0pt)
                    subtitle
                  },
                )
              }
            },
          )

          v(1fr)

          // Bottom metadata block
          if meta.len() > 0 {
            line(length: 100%, stroke: 0.8pt + palette.rule)
            v(13pt)
            set text(font: fonts.sans, size: 8.5pt, fill: palette.ink-muted)
            set par(justify: false, leading: 0.68em, spacing: 4pt)
            show strong: set text(weight: 600, fill: palette.ink-2)
            meta.join(linebreak())
          }
        },
      )
    }
  ]
}

// Restrained callout box aligned cleanly to reading column (or parent container)
#let callout(title: none, accent: auto, accent-dark: auto, body) = context {
  let t = _theme.get()
  let ac = if accent == auto { t.accent } else { accent }
  let ac-dark = if accent-dark != auto {
    accent-dark
  } else if accent == auto {
    t.accent-dark
  } else {
    ac
  }
  block(
    width: 100%,
    above: 16pt,
    below: 18pt,
    breakable: false,
    fill: palette.callout-bg,
    stroke: (left: 2.5pt + ac),
    inset: (x: 16pt, y: 13pt),
    {
      set text(font: fonts.sans, size: 8.8pt, fill: palette.ink-2)
      set par(justify: false, leading: 0.85em, spacing: 8pt)
      set list(indent: 0.8em, body-indent: 0.45em, spacing: 6.5pt)
      set enum(indent: 0.8em, body-indent: 0.45em, spacing: 6.5pt)
      show strong: set text(weight: 600, fill: ac-dark)
      if title != none {
        text(weight: 600, fill: ac-dark, title)
        v(6pt)
      }
      body
    },
  )
}

// Centered formula strip with hairline top/bottom borders
#let formula(body) = block(
  width: 100%,
  above: 13pt,
  below: 13pt,
  breakable: false,
  stroke: (top: 0.8pt + palette.rule, bottom: 0.8pt + palette.rule),
  inset: (y: 9pt),
  align(center, text(font: fonts.mono, size: 9.6pt, fill: palette.ink, tracking: 0.02em, body)),
)

// Bleed container for full-width appendices / tables (6.80in centered)
#let wide-block(body) = pad(
  x: -(measures.wide - measures.prose) / 2,
  body,
)

// Standalone full-width double-mat figure card (6.72in default, centered)
#let figure-block(caption: none, width: measures.figure, body) = {
  let bleed = (width - measures.prose) / 2
  pad(
    x: -bleed,
    block(
      width: 100%,
      above: 18pt,
      below: 20pt,
      breakable: false,
      {
        block(
          width: 100%,
          fill: palette.mat-bg,
          inset: 7.5pt,
          radius: 5pt,
          block(
            width: 100%,
            fill: palette.canvas-bg,
            inset: (x: 8pt, top: 8pt, bottom: 6pt),
            radius: 3pt,
            body,
          ),
        )
        if caption != none {
          v(9pt)
          pad(
            x: 2pt,
            {
              set text(font: fonts.sans, size: 8.1pt, fill: palette.ink-muted)
              set par(justify: false, leading: 0.72em, spacing: 0pt)
              show strong: set text(weight: 600, fill: palette.ink-strong)
              caption
            },
          )
        }
      },
    ),
  )
}

// Editorial hairline booktabs table with structurally coupled title & note widths.
// Cells may be passed flat (cell1, cell2, ...) or as row tuples ((c1, c2), (c3, c4)).
#let editorial-table(
  title: none,
  note: none,
  columns: auto,
  align: left,
  wide: false,
  compact: false,
  breakable: false,
  group-ends: (),
  header: (),
  ..rows,
) = {
  assert(
    rows.named().len() == 0,
    message: "editorial-table: unexpected named argument(s).",
  )

  let target-w = if wide { measures.wide } else { measures.prose }
  let bleed = (target-w - measures.prose) / 2
  let fs = if compact { 7.8pt } else { 8.3pt }
  let lead = if compact { 0.60em } else { 0.72em }
  let px = if compact { 5.5pt } else { 7.5pt }
  let py = if compact { 5.0pt } else { 7.5pt }

  let has-header = header.len() > 0
  let ncols = if has-header {
    header.len()
  } else if type(columns) == array {
    columns.len()
  } else if type(columns) == int {
    columns
  } else {
    1
  }
  let resolved-cols = if columns == auto {
    (1fr,) * ncols
  } else if type(columns) == int {
    (1fr,) * columns
  } else {
    columns
  }

  let flat-cells = rows.pos().flatten()
  assert(
    flat-cells.len() == 0 or calc.rem(flat-cells.len(), ncols) == 0,
    message: "editorial-table: cell count must be divisible by column count.",
  )
  let nrows = calc.quo(flat-cells.len(), ncols)
  let last-row-idx = if has-header { nrows } else { nrows - 1 }

  let inner = block(
    width: 100%,
    above: 18pt,
    below: 18pt,
    breakable: breakable,
    {
      if title != none {
        block(
          width: 100%,
          below: 8pt,
          sticky: true,
          text(
            font: fonts.sans,
            size: 8.7pt,
            weight: 600,
            fill: palette.ink-strong,
            title,
          ),
        )
      }

      {
        set text(
          font: fonts.sans,
          size: fs,
          fill: palette.ink-2,
          number-type: "lining",
          number-width: "tabular",
        )
        set par(justify: false, leading: lead, spacing: 0pt)
        show strong: set text(weight: 600, fill: palette.ink-strong)

        let tbl-stroke = (x, y) => {
          if y == 0 and has-header {
            (top: 1.2pt + palette.ink-strong, bottom: 0.9pt + palette.rule-strong)
          } else if y == last-row-idx {
            let top-b = if y == 0 and not has-header { 1.2pt + palette.ink-strong } else { none }
            (top: top-b, bottom: 1.0pt + palette.rule-strong)
          } else if y == 0 and not has-header {
            (top: 1.2pt + palette.ink-strong, bottom: 0.6pt + palette.rule)
          } else if group-ends.contains(if has-header { y } else { y + 1 }) {
            (bottom: 0.9pt + palette.rule-group)
          } else {
            (bottom: 0.6pt + palette.rule)
          }
        }

        let tbl-inset = (x, y) => (
          left: if x == 0 { 0pt } else { px },
          right: if x == ncols - 1 { 0pt } else { px },
          top: py,
          bottom: py,
        )

        if has-header {
          table(
            columns: resolved-cols,
            align: align,
            stroke: tbl-stroke,
            inset: tbl-inset,
            table.header(
              ..header.map(h => text(weight: 600, fill: palette.ink-strong, h)),
            ),
            ..flat-cells,
          )
        } else {
          table(
            columns: resolved-cols,
            align: align,
            stroke: tbl-stroke,
            inset: tbl-inset,
            ..flat-cells,
          )
        }
      }

      if note != none {
        v(7pt)
        set text(font: fonts.sans, size: 7.7pt, fill: palette.ink-muted)
        set par(justify: false, leading: 0.62em, spacing: 0pt)
        note
      }
    },
  )

  if wide { pad(x: -bleed, inner) } else { inner }
}

// Closing methodology / scope note
#let end-note(title: none, wide: false, body) = {
  let inner = block(
    width: 100%,
    above: 24pt,
    below: 0pt,
    stroke: (top: 0.8pt + palette.rule),
    inset: (top: 14pt),
    {
      set text(font: fonts.sans, size: 8.2pt, fill: palette.ink-muted)
      set par(justify: false, leading: 0.78em, spacing: 8pt)
      set list(indent: 0.8em, body-indent: 0.45em, spacing: 5.5pt)
      set enum(indent: 0.8em, body-indent: 0.45em, spacing: 5.5pt)
      show strong: set text(weight: 600, fill: palette.ink-strong)
      if title != none {
        block(below: 8pt, text(size: 9pt, weight: 600, fill: palette.ink-strong, title))
      }
      body
    },
  )
  if wide { wide-block(inner) } else { inner }
}

// ========================== L3: 1-PAGE SUMMARY PRIMITIVES ==========================

#let summary-header(org: none, title: [], subtitle: none, accent: auto) = context {
  let ac = if accent == auto { _theme.get().accent } else { accent }
  block(
    width: 100%,
    fill: palette.cover-bg,
    inset: (top: 0.38in, bottom: 0.30in, left: 0.56in, right: 0.56in),
    {
      if org != none {
        text(
          font: fonts.sans,
          size: 10pt,
          weight: 600,
          tracking: 0.08em,
          fill: palette.ink-2,
          org,
        )
        v(8pt)
      }
      {
        set text(font: fonts.serif, size: 25pt, weight: 400, fill: palette.ink-strong)
        set par(justify: false, leading: 0.42em, spacing: 0pt)
        title
      }
      if subtitle != none {
        v(7pt)
        text(font: fonts.sans, size: 10.2pt, weight: 500, fill: ac, subtitle)
      }
    },
  )
}

#let summary-row(prose: [], card-title: none, card-note: none, chart) = block(
  width: 100%,
  breakable: false,
  pad(
    x: 0.56in,
    grid(
      columns: (2.38in, 1fr),
      column-gutter: 0.28in,
      align: top,
      {
        set text(font: fonts.serif, size: 9.0pt, fill: palette.ink)
        show strong: set text(weight: 700, fill: palette.ink-strong)
        prose
      },
      block(
        width: 100%,
        fill: palette.canvas-bg,
        stroke: 0.75pt + rgb("#E8E4DB"),
        radius: 7pt,
        inset: (x: 13pt, top: 10pt, bottom: 8pt),
        breakable: false,
        {
          if card-title != none {
            block(
              below: 5pt,
              text(font: fonts.sans, size: 8.5pt, weight: 600, fill: palette.ink-strong, card-title),
            )
          }
          chart
          if card-note != none {
            v(5pt)
            set text(font: fonts.sans, size: 6.7pt, fill: palette.ink-muted)
            set par(justify: false, leading: 0.48em, spacing: 0pt)
            card-note
          }
        },
      ),
    ),
  ),
)

#let summary-footer(left: "", right: "") = pad(
  x: 0.56in,
  bottom: 0.24in,
  grid(
    columns: (1fr, auto),
    align: (std.left, std.right),
    text(font: fonts.sans, size: 8pt, fill: palette.ink-muted, left),
    text(font: fonts.sans, size: 8pt, fill: palette.ink-muted, right),
  ),
)
