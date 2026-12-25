#!/usr/bin/env python3
"""
clean-report — Headless Chrome/Edge PDF renderer with built-in typography pipeline.

Default pipeline:
  1. Deterministic number/unit and ordinal binding (no JS, safe in PDF text layer)
  2. Good Rag whole-paragraph line breaking (vendor MIT engine, skipped via --no-good-rag)
  3. Optional --preview: PNG export, page char stats, \\ufffe check, and read-only rag audit

Usage:
  python3 render.py report.html -o report.pdf
  python3 render.py report.html -o report.pdf --preview
  python3 render.py report.html -o report.pdf --no-good-rag --preview
"""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

BROWSER_CANDIDATES = {
    "Darwin": [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    ],
    "Linux": [
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "microsoft-edge",
    ],
    "Windows": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    ],
}

VENDOR_ENGINE_PATH = Path(__file__).resolve().parent / "vendor" / "goodrag-engine.mjs"

VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
})

SKIP_TEXT_TAGS = frozenset({
    "script", "style", "svg", "code", "pre", "title", "textarea", "math",
})

ORDINAL_RE = re.compile(r"第(\s*)(\d+)(\s*)(步|阶段|章|节|项|条|页|天|周|月|年|次)")
UNIT_RE = re.compile(
    r"(?<![A-Za-z0-9_])(\d+(?:\.\d+)?)\s+"
    r"(ms|s|MB|GB|KB|TB|%|‰|秒|分|时|天|周|月|年|米|倍|个|次|元|万|亿|条|项|页|行|步|阶段)"
    r"(?![A-Za-z0-9_])"
)

GOODRAG_BOOT_JS = r"""
window.__cleanReportGoodRagDone = false;
(function () {
  var TARGETS = '.cover-subtitle, .prose p, .prose-col p, .summary-prose, .end-note p';
  function runGoodRag() {
    var log = { applied: 0, total: 0, breaks: 0, errors: 0 };
    try {
      var engine = createEngine();
      var els = Array.prototype.slice.call(document.querySelectorAll(TARGETS));
      els.forEach(function (el) {
        if (el.closest('[data-good-rag="off"], .no-good-rag')) return;
        log.total++;
        var beforeBr = el.querySelectorAll('br.ar-br').length;
        try {
          var res = engine.ragWith(el, {});
          if (el.querySelector('code br.ar-br')) {
            engine.restore(el);
            log.reverted = (log.reverted || 0) + 1;
          } else {
            if (res) log.applied++;
            log.breaks += Math.max(0, el.querySelectorAll('br.ar-br').length - beforeBr);
          }
        } catch (e) {
          log.errors++;
        }
      });
    } catch (e) {
      log.errors++;
      log.fatal = String(e);
    }
    var tag = document.createElement('script');
    tag.id = '__clean_report_goodrag__';
    tag.type = 'application/json';
    tag.textContent = JSON.stringify(log);
    document.body.appendChild(tag);
    window.__cleanReportGoodRagDone = true;
  }
  function start() {
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () { setTimeout(runGoodRag, 30); });
    } else {
      setTimeout(runGoodRag, 80);
    }
  }
  if (document.readyState === 'complete') start();
  else window.addEventListener('load', start);
})();
"""

AUDIT_JS = r"""
(function () {
  var SELECTOR = '.cover-subtitle, .prose p, .prose-col p, .summary-prose';
  var UNITS = /^(ms|s|MB|GB|KB|TB|%|‰|秒|分|时|天|周|月|年|米|倍|个|次|元|万|亿|条|项|页|行|步|阶段)/;

  function getVisualLines(el) {
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    var frags = [];
    var node;
    while ((node = walker.nextNode())) {
      var text = node.data;
      if (!text || !text.length) continue;
      for (var i = 0; i < text.length; i++) {
        var ch = text[i];
        if (ch === '\n' || ch === '\r') continue;
        var r = document.createRange();
        r.setStart(node, i);
        r.setEnd(node, i + 1);
        var rects = r.getClientRects();
        if (!rects || !rects.length) continue;
        var rect = rects[rects.length - 1];
        if (rect.width === 0 && rect.height === 0 && /\s/.test(ch)) continue;
        frags.push({ ch: ch, left: rect.left, right: rect.right, cy: (rect.top + rect.bottom) / 2 });
      }
    }
    var lines = [];
    for (var j = 0; j < frags.length; j++) {
      var f = frags[j];
      var last = lines[lines.length - 1];
      if (last && Math.abs(f.cy - last.cy) <= 6) {
        last.left = Math.min(last.left, f.left);
        last.right = Math.max(last.right, f.right);
        last.text += f.ch;
        last.cy = (last.cy + f.cy) / 2;
      } else {
        lines.push({ left: f.left, right: f.right, cy: f.cy, text: f.ch });
      }
    }
    return lines.map(function (ln) {
      return { width: +(ln.right - ln.left).toFixed(2), text: ln.text.trim() };
    }).filter(function (ln) { return ln.text.length > 0; });
  }

  function countCoreChars(s) {
    var m = s.match(/[\u4e00-\u9fff\u3400-\u4dbfA-Za-z0-9]/g);
    return m ? m.length : 0;
  }

  function wordCountLike(s) {
    var cleaned = s.trim();
    return cleaned ? cleaned.split(/\s+/).filter(Boolean).length : 0;
  }

  function runAudit() {
    var els = Array.prototype.slice.call(document.querySelectorAll(SELECTOR));
    var items = [];
    els.forEach(function (el, idx) {
      var cs = getComputedStyle(el);
      var fontSize = parseFloat(cs.fontSize) || 13.7;
      var boxW = el.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0);
      var lines = getVisualLines(el);
      if (lines.length < 2) return;

      var body = lines.slice(0, -1);
      var last = lines[lines.length - 1];
      var maxW = Math.max.apply(null, body.map(function (l) { return l.width; }));
      var minW = Math.min.apply(null, body.map(function (l) { return l.width; }));
      var spreadPx = maxW - minW;
      var spreadEm = spreadPx / fontSize;
      var spreadPct = boxW > 0 ? (spreadPx / boxW) * 100 : 0;

      var issues = [];
      if (spreadEm > 1.8 || spreadPct > 10.0) issues.push('BAD_RAG');

      var lastCore = countCoreChars(last.text);
      var lastWords = wordCountLike(last.text);
      var lastPct = boxW > 0 ? (last.width / boxW) * 100 : 0;
      if (lastCore <= 2 || (!/[\u4e00-\u9fff]/.test(last.text) && lastWords === 1 && lastPct < 15)) issues.push('WIDOW');

      var splitUnits = [];
      for (var i = 0; i < lines.length - 1; i++) {
        var tail = lines[i].text.slice(-6);
        var head = lines[i + 1].text.slice(0, 8);
        var nm = tail.match(/(\d+)\s*$/);
        var um = head.match(UNITS);
        if (nm && um) {
          splitUnits.push(nm[1] + ' | ' + um[1]);
        } else if (/第\s*$/.test(tail)) {
          var dm = head.match(/^(\d+)/);
          if (dm) splitUnits.push('第 | ' + dm[1]);
        }
      }
      if (splitUnits.length) issues.push('SPLIT_UNIT');

      if (issues.length) {
        items.push({
          id: el.id || (el.tagName.toLowerCase() + '#' + (idx + 1)),
          lineCount: lines.length,
          spreadEm: +spreadEm.toFixed(2),
          spreadPct: +spreadPct.toFixed(1),
          lastLineChars: lastCore,
          lastLinePct: +lastPct.toFixed(1),
          lastLineText: last.text.slice(0, 24),
          splitUnits: splitUnits,
          issues: issues
        });
      }
    });

    var layoutIssues = [];
    if (!document.body.classList.contains('mode-summary')) {
      var tables = Array.prototype.slice.call(document.querySelectorAll('table.hairline, table.editorial'));
      tables.forEach(function (tbl, tidx) {
        var tr = tbl.getBoundingClientRect();
        if (tr.width <= 0) return;
        var prev = tbl.previousElementSibling;
        if (prev && prev.classList.contains('table-title')) {
          var pr = prev.getBoundingClientRect();
          var dl = Math.abs(pr.left - tr.left);
          var dw = Math.abs(pr.width - tr.width);
          if (dl > 4 || dw > 4) {
            layoutIssues.push({
              type: 'TABLE_MISALIGN',
              target: 'table#' + (tidx + 1) + ' title',
              detail: 'left_diff=' + dl.toFixed(1) + 'px width_diff=' + dw.toFixed(1) + 'px'
            });
          }
        }
        var next = tbl.nextElementSibling;
        if (next && next.classList.contains('table-note')) {
          var nr = next.getBoundingClientRect();
          var dl2 = Math.abs(nr.left - tr.left);
          var dw2 = Math.abs(nr.width - tr.width);
          if (dl2 > 4 || dw2 > 4) {
            layoutIssues.push({
              type: 'TABLE_MISALIGN',
              target: 'table#' + (tidx + 1) + ' note',
              detail: 'left_diff=' + dl2.toFixed(1) + 'px width_diff=' + dw2.toFixed(1) + 'px'
            });
          }
        }
      });

      var proseRef = document.querySelector('.prose, .prose-col');
      if (proseRef) {
        var proseRect = proseRef.getBoundingClientRect();
        var callouts = Array.prototype.slice.call(document.querySelectorAll('.callout, blockquote'));
        callouts.forEach(function (el, cidx) {
          if (el.closest('.wide-col')) return;
          var cr = el.getBoundingClientRect();
          if (cr.width <= 0) return;
          var dl = Math.abs(cr.left - proseRect.left);
          var dw = Math.abs(cr.width - proseRect.width);
          if (dl > 4 || dw > 4) {
            layoutIssues.push({
              type: 'CALLOUT_MISALIGN',
              target: el.tagName.toLowerCase() + '.callout#' + (cidx + 1),
              detail: 'left_diff=' + dl.toFixed(1) + 'px width_diff=' + dw.toFixed(1) + 'px'
            });
          }
        });
      }
    }

    var tag = document.createElement('script');
    tag.id = '__rag_audit__';
    tag.type = 'application/json';
    tag.textContent = JSON.stringify({ auditedBlocks: els.length, flagged: items, layoutIssues: layoutIssues });
    document.body.appendChild(tag);
  }

  function waitThenRun() {
    if (window.__cleanReportGoodRagDone === false) {
      setTimeout(waitThenRun, 40);
      return;
    }
    setTimeout(runAudit, 50);
  }

  function start() {
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(waitThenRun);
    } else {
      setTimeout(waitThenRun, 100);
    }
  }
  if (document.readyState === 'complete') start();
  else window.addEventListener('load', start);
})();
"""


def _protect_text_node(text: str) -> str:
    """Bind Chinese ordinals ('第 N 阶段') and spaced number+unit ('128 ms', '3.5 秒')."""
    out: list[str] = []
    pos = 0
    for m in ORDINAL_RE.finditer(text):
        before = text[pos:m.start()]
        if before:
            out.append(UNIT_RE.sub(r"\1&nbsp;\2", before))
        s1 = "&nbsp;" if m.group(1) else ""
        s2 = "&nbsp;" if m.group(3) else ""
        out.append(f'<span class="nowrap">第{s1}{m.group(2)}{s2}{m.group(4)}</span>')
        pos = m.end()
    tail = text[pos:]
    if tail:
        out.append(UNIT_RE.sub(r"\1&nbsp;\2", tail))
    return "".join(out)


class _UnitBinder(HTMLParser):
    """Stream HTML verbatim while rewriting only eligible plain-text nodes."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.out: list[str] = []
        self._stack: list[tuple[str, bool]] = []
        self._skip_depth = 0
        self._nowrap_depth = 0

    def _has_nowrap(self, attrs: list[tuple[str, str | None]]) -> bool:
        for k, v in attrs:
            if k == "class" and v and "nowrap" in v.split():
                return True
        return False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        raw = self.get_starttag_text()
        self.out.append(raw if raw is not None else f"<{tag}>")
        t = tag.lower()
        if t in VOID_TAGS:
            return
        is_skip = t in SKIP_TEXT_TAGS
        is_nowrap = self._has_nowrap(attrs)
        self._stack.append((t, is_nowrap))
        if is_skip:
            self._skip_depth += 1
        if is_nowrap:
            self._nowrap_depth += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        raw = self.get_starttag_text()
        self.out.append(raw if raw is not None else f"<{tag}/>")

    def handle_endtag(self, tag: str) -> None:
        self.out.append(f"</{tag}>")
        t = tag.lower()
        if t in VOID_TAGS or not self._stack:
            return
        # Unwind safely even if HTML omits an optional closing tag
        for idx in range(len(self._stack) - 1, -1, -1):
            if self._stack[idx][0] == t:
                for popped_tag, popped_nowrap in self._stack[idx:]:
                    if popped_tag in SKIP_TEXT_TAGS:
                        self._skip_depth = max(0, self._skip_depth - 1)
                    if popped_nowrap:
                        self._nowrap_depth = max(0, self._nowrap_depth - 1)
                del self._stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and self._nowrap_depth == 0:
            self.out.append(_protect_text_node(data))
        else:
            self.out.append(data)

    def handle_entityref(self, name: str) -> None:
        self.out.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.out.append(f"&#{name};")

    def handle_comment(self, data: str) -> None:
        self.out.append(f"<!--{data}-->")

    def handle_decl(self, decl: str) -> None:
        self.out.append(f"<!{decl}>")

    def handle_pi(self, data: str) -> None:
        self.out.append(f"<?{data}>")


def protect_units_in_html(html: str) -> str:
    parser = _UnitBinder()
    parser.feed(html)
    parser.close()
    return "".join(parser.out)


def _load_goodrag_script() -> str:
    if not VENDOR_ENGINE_PATH.exists():
        raise FileNotFoundError(f"Good Rag vendor engine missing: {VENDOR_ENGINE_PATH}")
    raw = VENDOR_ENGINE_PATH.read_text(encoding="utf-8")
    marker = "\nlet engine;"
    idx = raw.find(marker)
    core = raw[:idx] if idx >= 0 else raw
    # Escape closing script literal defensively for inline embedding
    core = re.sub(r"</script", r"<\/script", core, flags=re.IGNORECASE)
    return f"<script>\n(function(){{\n{core}\n{GOODRAG_BOOT_JS}\n}})();\n</script>"


def _inject_before_close(html: str, tag_name: str, snippet: str) -> str:
    pattern = re.compile(rf"</{tag_name}\s*>", re.IGNORECASE)
    m = pattern.search(html)
    if m:
        return html[:m.start()] + snippet + "\n" + html[m.start():]
    return html + "\n" + snippet


def _protect_hyphen_code(html: str) -> str:
    """Keep short inline hyphenated <code> chips unbroken to prevent Skia/PDF \\ufffe glyphs."""
    code_re = re.compile(r"<code(\s[^>]*)?>([^<]{1,28})</code>", re.IGNORECASE)
    skip_re = re.compile(r"(<(?:script|style|svg|pre)\b[^>]*>.*?</(?:script|style|svg|pre)>)", re.IGNORECASE | re.DOTALL)

    def repl_code(m: re.Match) -> str:
        attrs = m.group(1) or ""
        inner = m.group(2)
        if "-" not in inner or "\n" in inner:
            return m.group(0)
        cm = re.search(r'\bclass\s*=\s*(["\'])(.*?)\1', attrs, re.IGNORECASE)
        if cm:
            classes = cm.group(2).split()
            if "nowrap" not in classes:
                classes.append("nowrap")
                new_cls = f'class={cm.group(1)}{" ".join(classes)}{cm.group(1)}'
                attrs = attrs[:cm.start()] + new_cls + attrs[cm.end():]
        else:
            attrs = attrs + ' class="nowrap"'
        return f"<code{attrs}>{inner}</code>"

    parts = skip_re.split(html)
    for i in range(0, len(parts), 2):
        parts[i] = code_re.sub(repl_code, parts[i])
    return "".join(parts)


def prepare_html(html: str, good_rag: bool) -> str:
    # Stage 1: bind numbers/units, Chinese ordinals, and short hyphenated inline <code>
    out = _protect_hyphen_code(protect_units_in_html(html))
    # Ensure .nowrap utility exists even for older HTML documents without updated report.css
    if ".nowrap" not in out and "<style" in out.lower():
        out = _inject_before_close(out, "head", "<style>.nowrap{white-space:nowrap;}</style>")
    # Stage 2: inject vendored Good Rag engine (unless opted out)
    if good_rag:
        out = _inject_before_close(out, "body", _load_goodrag_script())
    return out


def _browser_candidates(sys_name: str) -> list[str]:
    candidates = list(BROWSER_CANDIDATES.get(sys_name, []))
    if sys_name == "Windows":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            base = Path(local_app_data)
            candidates.extend([
                str(base / "Google" / "Chrome" / "Application" / "chrome.exe"),
                str(base / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
                str(base / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe"),
            ])
        candidates.extend(["chrome", "msedge"])
    return candidates


def find_browser() -> str:
    env_bin = os.environ.get("CLEAN_REPORT_BROWSER")
    if env_bin and Path(env_bin).exists():
        return env_bin

    sys_name = platform.system()
    for cand in _browser_candidates(sys_name):
        if Path(cand).exists():
            return cand
        found = shutil.which(cand)
        if found:
            return found

    raise RuntimeError(
        "No Chromium-based browser (Chrome / Chromium / Edge) found. "
        "Install Google Chrome or set CLEAN_REPORT_BROWSER=/path/to/browser."
    )


def export_previews(pdf_path: Path, preview_dir: Path, scale: float = 1.5) -> tuple[int, list[int], int]:
    preview_dir.mkdir(parents=True, exist_ok=True)
    for stale in preview_dir.glob("page_*.png"):
        stale.unlink(missing_ok=True)

    uv = shutil.which("uv")
    code = (
        "import json, os, sys, pypdfium2 as pdfium\n"
        "pdf_path, out_dir, scale = sys.argv[1], sys.argv[2], float(sys.argv[3])\n"
        "pdf = pdfium.PdfDocument(pdf_path)\n"
        "counts = []\n"
        "bad = 0\n"
        "for i in range(len(pdf)):\n"
        "    pdf[i].render(scale=scale).to_pil().save(os.path.join(out_dir, f'page_{i+1}.png'))\n"
        "    t = pdf[i].get_textpage().get_text_range()\n"
        "    bad += t.count(chr(0xfffe))\n"
        "    counts.append(len(''.join(t.split())))\n"
        "print(json.dumps({'counts': counts, 'bad': bad}))\n"
    )
    if uv:
        cmd = [
            uv, "run", "--no-project", "--with", "pypdfium2", "--with", "pillow",
            "python", "-c", code, str(pdf_path), str(preview_dir), str(scale),
        ]
    else:
        cmd = [sys.executable, "-c", code, str(pdf_path), str(preview_dir), str(scale)]

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        sys.exit(
            "Error: preview export failed (install `uv` or `pypdfium2` + `pillow` to enable --preview).\n"
            f"{proc.stderr.strip()}"
        )
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    counts = payload["counts"]
    return len(counts), counts, payload["bad"]


def audit_typography(prepared_html: str, work_dir: Path, browser: str) -> tuple[dict | None, dict | None]:
    """Run read-only Good Rag-style rag/widow/unit audit in Headless Chrome."""
    audit_html = _inject_before_close(prepared_html, "body", f"<script>{AUDIT_JS}</script>")
    fd, tmp_name = tempfile.mkstemp(prefix=".clean_report_audit_", suffix=".html", dir=str(work_dir))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        tmp_path.write_text(audit_html, encoding="utf-8")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--window-size=816,1056",
            "--virtual-time-budget=5000",
            "--dump-dom",
            tmp_path.as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            return None, None

        gr_match = re.search(
            r'<script id="__clean_report_goodrag__" type="application/json">(.*?)</script>',
            proc.stdout,
            re.DOTALL,
        )
        audit_match = re.search(
            r'<script id="__rag_audit__" type="application/json">(.*?)</script>',
            proc.stdout,
            re.DOTALL,
        )
        gr_log = json.loads(gr_match.group(1)) if gr_match else None
        audit_log = json.loads(audit_match.group(1)) if audit_match else None
        return gr_log, audit_log
    finally:
        tmp_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Render editorial HTML to PDF via Headless Chrome.")
    parser.add_argument("html", help="Input HTML file")
    parser.add_argument("-o", "--output", help="Output PDF path (defaults to <html_stem>.pdf)")
    parser.add_argument("--preview", action="store_true", help="Export PNG previews and run typography audit")
    parser.add_argument("--preview-dir", help="Directory for preview PNGs (default: <output_dir>/preview)")
    parser.add_argument(
        "--no-good-rag",
        action="store_true",
        help="Disable default Good Rag line-breaking injection (keeps number/unit binding)",
    )
    args = parser.parse_args()

    html_path = Path(args.html).resolve()
    if not html_path.exists():
        sys.exit(f"Error: HTML file not found: {html_path}")

    pdf_path = Path(args.output).resolve() if args.output else html_path.with_suffix(".pdf")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    browser = find_browser()
    use_good_rag = not args.no_good_rag
    prepared_html = prepare_html(html_path.read_text(encoding="utf-8"), good_rag=use_good_rag)

    # Write temporary prepared HTML next to source so relative assets resolve cleanly
    html_fd, tmp_html_name = tempfile.mkstemp(prefix=".clean_report_src_", suffix=".html", dir=str(html_path.parent))
    os.close(html_fd)
    tmp_html = Path(tmp_html_name)

    pdf_fd, tmp_pdf_name = tempfile.mkstemp(prefix=".clean_report_", suffix=".pdf", dir=str(pdf_path.parent))
    os.close(pdf_fd)
    tmp_pdf = Path(tmp_pdf_name)

    try:
        tmp_html.write_text(prepared_html, encoding="utf-8")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
        ]
        if use_good_rag:
            cmd.append("--virtual-time-budget=5000")
        cmd.extend([f"--print-to-pdf={tmp_pdf}", tmp_html.as_uri()])

        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0 or not tmp_pdf.exists() or tmp_pdf.stat().st_size == 0:
            sys.exit(f"Error: PDF render failed (exit {proc.returncode}).\n{proc.stderr.strip()}")
        os.replace(tmp_pdf, pdf_path)
    finally:
        tmp_html.unlink(missing_ok=True)
        tmp_pdf.unlink(missing_ok=True)

    size_kb = pdf_path.stat().st_size / 1024
    print(f"OK: {pdf_path} ({size_kb:.1f} KB)")

    if args.preview:
        pdir = Path(args.preview_dir).resolve() if args.preview_dir else pdf_path.parent / "preview"
        pages, char_counts, corrupted_count = export_previews(pdf_path, pdir)
        summary = ", ".join(f"P{i+1}:{c}" for i, c in enumerate(char_counts))
        print(f"Previews: {pages} page(s) -> {pdir}")
        print(f"Chars/page: {summary}")
        sparse = [f"P{i+1}({c})" for i, c in enumerate(char_counts) if i > 0 and c < 100]
        if sparse:
            print(f"WARN: sparse body page(s) detected: {', '.join(sparse)}")
        if corrupted_count > 0:
            print(
                f"WARN: PDF text layer contains {corrupted_count} corrupted glyph(s) (\\ufffe); "
                "prefer installed system fonts over @font-face VF TTFs."
            )

        gr_log, audit_log = audit_typography(prepared_html, html_path.parent, browser)
        if not use_good_rag:
            print("Good Rag: disabled")
        elif gr_log:
            extra = []
            if gr_log.get("reverted"):
                extra.append(f"reverted={gr_log['reverted']}")
            if gr_log.get("errors"):
                extra.append(f"errors={gr_log['errors']}")
            extra_note = f", {', '.join(extra)}" if extra else ""
            print(f"Good Rag: applied {gr_log['applied']}/{gr_log['total']} blocks ({gr_log['breaks']} breaks{extra_note})")
        else:
            print("WARN: Good Rag execution log missing in typography audit")

        if audit_log:
            flagged = audit_log.get("flagged", [])
            if not flagged:
                print(f"Typography: OK ({audit_log['auditedBlocks']} blocks audited)")
            else:
                print(f"Typography: {len(flagged)} warning(s) ({audit_log['auditedBlocks']} blocks audited)")
                for it in flagged:
                    tags = ",".join(it["issues"])
                    detail = f"spread={it['spreadEm']}em({it['spreadPct']}%)"
                    if "WIDOW" in it["issues"]:
                        detail += f" last={it['lastLineChars']}ch({it['lastLineText']})"
                    if it["splitUnits"]:
                        detail += f" split={','.join(it['splitUnits'])}"
                    print(f"WARN: typography [{it['id']}] {tags} — {detail}")
            layout_issues = audit_log.get("layoutIssues", [])
            if not layout_issues:
                print("Layout alignment: OK")
            else:
                for li in layout_issues:
                    print(f"WARN: layout [{li['type']}] {li['target']} — {li['detail']}")
        else:
            print("WARN: typography audit did not return results")


if __name__ == "__main__":
    main()
