"""Optional read-only PDF text-layer & layout audit for clean-report.

Requires `pypdfium2` and `pdfminer.six`. Imported optionally by `render.py`.
Returns a 3-state tuple:
  ("OK", payload_dict)
  ("SKIPPED", reason_str)
  ("FAILED", error_str)
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

COL_W_PT = 5.15 * 72.0  # 370.8 pt
COL_X0_MIN = 114.0
COL_X0_MAX = 136.0
COL_X1_MAX = 502.0  # slight allowance for glyph/punctuation overhang

BODY_FONT_HINTS = ("Serif", "Song", "SimSun", "Charter", "Libertinus")
UNITS_RE = re.compile(
    r"^(ms|s|KB|MB|GB|TB|KiB|MiB|GiB|TiB|vCPU|%|‰|秒|分|时|天|周|月|年|米|倍|个|次|元|万|亿|条|项|页|行|步|阶段)"
)


def _core_chars(s: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff\u3400-\u4dbfA-Za-z0-9]", s))


def _looks_like_cover(layout: Any, char_count: int) -> bool:
    """Heuristic cover detection so coverless multi-page reports still audit page 1."""
    from pdfminer.layout import LTChar, LTTextContainer, LTTextLine

    if char_count < 320:
        return True
    for elem in layout:
        if not isinstance(elem, LTTextContainer):
            continue
        for line in elem:
            if not isinstance(line, LTTextLine):
                continue
            sizes = [c.size for c in line if isinstance(c, LTChar)]
            if sizes and max(sizes) >= 24.0:
                return True
    return False


def audit_pdf(pdf_path: Path) -> tuple[str, dict[str, Any] | str]:
    try:
        import pypdfium2 as pdfium
        from pdfminer.high_level import extract_pages
        from pdfminer.layout import LTChar, LTTextContainer, LTTextLine
    except ImportError:
        return ("SKIPPED", "optional dependencies unavailable (pip install pypdfium2 pdfminer.six)")

    try:
        logging.getLogger("pdfminer").setLevel(logging.ERROR)

        pdf = pdfium.PdfDocument(str(pdf_path))
        page_chars: list[int] = []
        bad_ufffe = 0
        bad_u200b = 0
        try:
            num_pages = len(pdf)
            for i in range(num_pages):
                page = pdf[i]
                textpage = page.get_textpage()
                try:
                    text = textpage.get_text_range()
                finally:
                    textpage.close()
                    page.close()
                bad_ufffe += text.count("\ufffe")
                bad_u200b += text.count("\u200b")
                page_chars.append(len("".join(text.split())))
        finally:
            pdf.close()

        paragraphs: list[dict[str, Any]] = []
        overflow_lines: list[dict[str, Any]] = []

        for pnum, layout in enumerate(extract_pages(str(pdf_path)), 1):
            if pnum == 1 and num_pages > 1 and _looks_like_cover(layout, page_chars[0]):
                continue

            raw_lines: list[dict[str, Any]] = []
            for elem in layout:
                if not isinstance(elem, LTTextContainer):
                    continue
                for line in elem:
                    if not isinstance(line, LTTextLine):
                        continue
                    txt = line.get_text().strip()
                    if not txt or line.y0 < 52:
                        continue
                    chars = [c for c in line if isinstance(c, LTChar)]
                    if not chars:
                        continue
                    max_sz = max(c.size for c in chars)
                    fonts = [c.fontname for c in chars]
                    if not (9.4 <= max_sz <= 11.4):
                        continue
                    if not any(any(h in f for h in BODY_FONT_HINTS) for f in fonts):
                        continue
                    if not (COL_X0_MIN <= line.x0 <= COL_X0_MAX):
                        continue
                    cy = (line.y0 + line.y1) / 2.0
                    raw_lines.append({"cy": cy, "x0": line.x0, "x1": line.x1, "txt": txt})

            raw_lines.sort(key=lambda d: (-d["cy"], d["x0"]))
            merged: list[dict[str, Any]] = []
            for seg in raw_lines:
                if merged and abs(merged[-1]["cy"] - seg["cy"]) <= 4.5:
                    m = merged[-1]
                    m["x0"] = min(m["x0"], seg["x0"])
                    m["x1"] = max(m["x1"], seg["x1"])
                    m["txt"] += " " + seg["txt"]
                else:
                    merged.append(dict(seg))

            cur: list[dict[str, Any]] = []
            for ln in merged:
                ln["w"] = ln["x1"] - ln["x0"]
                ln["fill"] = (ln["w"] / COL_W_PT) * 100.0
                if ln["x1"] > COL_X1_MAX:
                    overflow_lines.append({
                        "page": pnum,
                        "x1": round(ln["x1"], 1),
                        "text": ln["txt"][:32],
                    })
                if cur and (cur[-1]["cy"] - ln["cy"]) > 23.0:
                    paragraphs.append({"page": pnum, "lines": cur})
                    cur = [ln]
                else:
                    cur.append(ln)
            if cur:
                paragraphs.append({"page": pnum, "lines": cur})

        flagged: list[dict[str, Any]] = []
        multi_count = 0
        for idx, p in enumerate(paragraphs, 1):
            lines = p["lines"]
            if len(lines) < 2:
                continue
            multi_count += 1
            nonfinal = lines[:-1]
            last = lines[-1]
            max_fill = max(ln["fill"] for ln in nonfinal)
            min_fill = min(ln["fill"] for ln in nonfinal)
            spread_em = (
                (max(ln["w"] for ln in nonfinal) - min(ln["w"] for ln in nonfinal)) / 10.3
                if len(nonfinal) >= 2
                else 0.0
            )
            issues: list[str] = []
            if max_fill < 90.0:
                issues.append("PARAGRAPH_UNDERFILL")
            if len(nonfinal) >= 2 and min_fill < 72.0:
                issues.append("SHORT_LINE")
            last_cc = _core_chars(last["txt"])
            if last_cc <= 2:
                issues.append("SHORT_LAST_LINE")

            splits: list[str] = []
            for i in range(len(lines) - 1):
                tail = lines[i]["txt"][-6:]
                head = lines[i + 1]["txt"][:8]
                nm = re.search(r"(\d+)\s*$", tail)
                um = UNITS_RE.match(head)
                if nm and um:
                    splits.append(f"{nm.group(1)} | {um.group(1)}")
                elif re.search(r"第\s*$", tail):
                    dm = re.match(r"^(\d+)", head)
                    if dm:
                        splits.append(f"第 | {dm.group(1)}")
            if splits:
                issues.append("SPLIT_UNIT")

            if issues:
                flagged.append({
                    "id": f"P{p['page']}#{idx}",
                    "issues": issues,
                    "maxFill": round(max_fill, 1),
                    "minFill": round(min_fill, 1),
                    "spreadEm": round(spread_em, 2),
                    "lastChars": last_cc,
                    "lastText": last["txt"][:20],
                    "splits": splits,
                })

        return (
            "OK",
            {
                "pages": num_pages,
                "pageChars": page_chars,
                "ufffe": bad_ufffe,
                "u200b": bad_u200b,
                "auditedParas": multi_count,
                "overflow": overflow_lines,
                "flagged": flagged,
            },
        )
    except Exception as exc:  # noqa: BLE001
        return ("FAILED", f"{type(exc).__name__}: {exc}")
