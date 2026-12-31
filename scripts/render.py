#!/usr/bin/env python3
"""
clean-report v1.0.0 — Typst native PDF renderer with safe file handling,
native `--deps` SVG lint, PNG preview export, and optional `audit.py` checks.

Requires: Python >= 3.10 and Typst >= 0.15.0 (zero required third-party Python packages).
Optional audit: `pip install pypdfium2 pdfminer.six` (never downloaded implicitly).

Usage:
  python3 render.py report.typ -o report.pdf
  python3 render.py report.typ -o report.pdf --preview
  python3 render.py report.typ -o report.pdf --preview --preview-dir preview
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
PACKAGES_DIR = SKILL_DIR / "packages"

TYPST_CANDIDATES = {
    "Darwin": [
        "/opt/homebrew/bin/typst",
        "/usr/local/bin/typst",
        str(Path.home() / ".cargo" / "bin" / "typst"),
    ],
    "Linux": [
        "/usr/local/bin/typst",
        "/usr/bin/typst",
        str(Path.home() / ".cargo" / "bin" / "typst"),
    ],
    "Windows": [
        str(Path.home() / ".cargo" / "bin" / "typst.exe"),
        str(Path.home() / "scoop" / "shims" / "typst.exe"),
    ],
}

# Expected cross-platform fallback families whose absence on one OS is benign.
# Primary fonts (Source Han Serif SC, HarmonyOS Sans*, IBM Plex Mono) and any
# user-specified custom fonts are ALWAYS surfaced if missing.
EXPECTED_FALLBACK_FONTS = frozenset({
    "noto serif cjk sc",
    "simsun",
    "stsong",
    "songti sc",
    "noto sans cjk sc",
    "microsoft yahei",
    "pingfang sc",
    "sf mono",
    "cascadia mono",
    "consolas",
    "menlo",
    "charter",
})

CJK_FONT_HINTS = (
    "HarmonyOS Sans SC",
    "Source Han Sans",
    "Source Han Serif",
    "Noto Sans CJK",
    "Noto Serif CJK",
    "Noto Sans SC",
    "Noto Serif SC",
    "PingFang SC",
    "Hiragino Sans",
    "Microsoft YaHei",
    "SimHei",
    "SimSun",
    "Songti SC",
)

PAGE_PNG_RE = re.compile(r"^page_(\d+)\.png$")


def find_typst() -> str:
    env_bin = os.environ.get("CLEAN_REPORT_TYPST")
    if env_bin and Path(env_bin).exists():
        return env_bin

    found = shutil.which("typst")
    if found:
        return found

    sys_name = platform.system()
    for cand in TYPST_CANDIDATES.get(sys_name, []):
        if Path(cand).exists():
            return cand

    if sys_name == "Windows":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            winget_link = Path(local_app_data) / "Microsoft" / "WinGet" / "Links" / "typst.exe"
            if winget_link.exists():
                return str(winget_link)
            winget_pkgs = Path(local_app_data) / "Microsoft" / "WinGet" / "Packages"
            if winget_pkgs.exists():
                for exe in winget_pkgs.glob("Typst.Typst_*/**/typst.exe"):
                    return str(exe)

    raise RuntimeError(
        "Typst CLI not found.\n"
        "  macOS:   brew install typst\n"
        "  Windows: winget install Typst.Typst  (or: scoop install typst)\n"
        "  Linux:   cargo install --locked typst-cli\n"
        "Or set CLEAN_REPORT_TYPST=/path/to/typst."
    )


def check_windows_font_pitfalls() -> list[str]:
    """Warn on Windows if SourceHanSerifSC-VF.ttf is installed (causes tofu under Typst 0.15)."""
    if platform.system() != "Windows":
        return []
    candidates = [Path(r"C:\Windows\Fonts\SourceHanSerifSC-VF.ttf")]
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "Microsoft" / "Windows" / "Fonts" / "SourceHanSerifSC-VF.ttf")
    found = [str(p) for p in candidates if p.exists()]
    if not found:
        return []
    return [
        "Detected SourceHanSerifSC-VF.ttf on Windows ("
        + ", ".join(found)
        + "), which renders CJK prose as tofu boxes in Typst 0.15; "
        "uninstall it and install static SourceHanSerifSC-{Regular,Medium,SemiBold,Bold}.otf instead (see README.md)."
    ]


def filter_typst_warnings(stderr: str) -> list[str]:
    """Keep all errors/real warnings and suppress only expected cross-platform fallback misses."""
    out: list[str] = []
    for raw in stderr.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.search(r"warning:\s*unknown font family:\s*(.+)$", line, re.IGNORECASE)
        if m:
            fam = m.group(1).strip().lower()
            if fam in EXPECTED_FALLBACK_FONTS:
                continue
        out.append(line)
    return out


def lint_svg_deps(deps_path: Path, base_dir: Path) -> list[str]:
    """Inspect SVG files actually loaded by Typst (via `--deps-format json`)."""
    warnings: list[str] = []
    if not deps_path.exists():
        return warnings
    try:
        payload = json.loads(deps_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        warnings.append(f"SVG lint skipped (failed to read deps): {exc}")
        return warnings

    inputs = payload.get("inputs", []) if isinstance(payload, dict) else []
    seen: set[Path] = set()
    for raw_inp in inputs:
        p = Path(raw_inp)
        if not p.is_absolute():
            p = (base_dir / p).resolve()
        else:
            p = p.resolve()
        if p in seen or p.suffix.lower() != ".svg" or not p.is_file():
            continue
        seen.add(p)
        try:
            svg_txt = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = p.name
        if "var(--" in svg_txt:
            warnings.append(
                f"SVG [{rel}] uses CSS var(--...) which Typst/usvg ignores; use explicit hex colors & font names."
            )
        if "<text" in svg_txt:
            has_cjk_text = bool(re.search(r"[\u4e00-\u9fff]", svg_txt))
            has_cjk_font = any(hint in svg_txt for hint in CJK_FONT_HINTS)
            if has_cjk_text and not has_cjk_font:
                warnings.append(
                    f"SVG [{rel}] contains CJK text without explicit CJK font-family; "
                    'add font-family="HarmonyOS Sans, HarmonyOS Sans SC, PingFang SC, Microsoft YaHei, sans-serif".'
                )
    return warnings


def export_previews_typst(typst_bin: str, typ_path: Path, preview_dir: Path, ppi: int = 144) -> list[Path]:
    """Export PNGs into a temp directory first, then safely publish page_<N>.png files."""
    preview_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".clean_report_png_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        pattern = tmp_dir / "page_{p}.png"
        cmd = [
            typst_bin,
            "compile",
            "--package-path",
            str(PACKAGES_DIR),
            "--diagnostic-format",
            "short",
            "--format",
            "png",
            "--ppi",
            str(ppi),
            str(typ_path),
            str(pattern),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            sys.exit(f"Error: PNG preview export failed.\n{proc.stderr.strip()}")

        rendered = sorted(
            (p for p in tmp_dir.iterdir() if PAGE_PNG_RE.match(p.name)),
            key=lambda p: int(PAGE_PNG_RE.match(p.name).group(1)),  # type: ignore[union-attr]
        )
        if not rendered:
            sys.exit("Error: PNG preview export produced no pages.")

        published: list[Path] = []
        for src in rendered:
            dst = preview_dir / src.name
            tmp_dst = preview_dir / f".{src.name}.tmp"
            shutil.copy2(src, tmp_dst)
            os.replace(tmp_dst, dst)
            published.append(dst)

        # Only prune leftover numeric page_<N>.png strictly beyond the new page count.
        # Never touch non-matching files such as page_cover.png or user screenshots.
        new_count = len(rendered)
        for existing in preview_dir.iterdir():
            m = PAGE_PNG_RE.match(existing.name)
            if m and int(m.group(1)) > new_count:
                existing.unlink(missing_ok=True)

        return published


def run_optional_audit(pdf_path: Path) -> None:
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    import audit as cr_audit  # noqa: E402

    status, payload = cr_audit.audit_pdf(pdf_path)
    if status == "SKIPPED":
        print(f"AUDIT SKIPPED: {payload}")
        return
    if status == "FAILED":
        print(f"AUDIT FAILED: {payload}")
        return

    assert isinstance(payload, dict)
    chars_str = ", ".join(f"P{i + 1}:{c}" for i, c in enumerate(payload["pageChars"]))
    print(f"Chars/page: {chars_str}")
    sparse = [f"P{i + 1}({c})" for i, c in enumerate(payload["pageChars"]) if i > 0 and c < 100]
    if sparse:
        print(f"WARN: sparse body page(s) detected: {', '.join(sparse)}")
    if payload["ufffe"] > 0:
        print(f"WARN: PDF text layer contains {payload['ufffe']} corrupted glyph(s) (\\ufffe).")
    if payload["u200b"] > 0:
        print(f"WARN: PDF text layer contains {payload['u200b']} zero-width space(s) (\\u200b).")
    for ov in payload["overflow"]:
        print(f"WARN: typography [P{ov['page']}] OVERFLOW (x1={ov['x1']}pt) — {ov['text']}")

    flagged = payload["flagged"]
    audited_paras = payload["auditedParas"]
    if audited_paras == 0:
        print("Typography: N/A (no eligible prose paragraphs)")
    elif not flagged:
        print(f"Typography: OK ({audited_paras} multi-line prose paragraph(s) audited)")
    else:
        print(f"Typography: {len(flagged)} warning(s) ({audited_paras} paragraph(s) audited)")
        for it in flagged:
            tags = ",".join(it["issues"])
            detail = f"maxFill={it['maxFill']}%, minFill={it['minFill']}%, spread={it['spreadEm']}em"
            if "SHORT_LAST_LINE" in it["issues"]:
                detail += f", last={it['lastChars']}ch({it['lastText']})"
            if it["splits"]:
                detail += f", split={','.join(it['splits'])}"
            print(f"WARN: typography [{it['id']}] {tags} — {detail}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render editorial Typst (.typ) to PDF.")
    parser.add_argument("typ", help="Input .typ file")
    parser.add_argument("-o", "--output", help="Output .pdf path (defaults to <stem>.pdf)")
    parser.add_argument("--preview", action="store_true", help="Export PNG previews and run PDF audit")
    parser.add_argument("--preview-dir", help="Directory for preview PNGs (default: <output_dir>/preview)")
    parser.add_argument("--ppi", type=int, default=144, help="PNG preview PPI (default: 144)")
    args = parser.parse_args()

    typ_path = Path(args.typ).resolve()
    if not typ_path.is_file() or typ_path.suffix.lower() != ".typ":
        parser.error("Input must be an existing .typ file.")

    pdf_path = Path(args.output).resolve() if args.output else typ_path.with_suffix(".pdf")
    if pdf_path.suffix.lower() != ".pdf":
        parser.error("Output must be a .pdf file.")
    if pdf_path == typ_path or (pdf_path.exists() and os.path.samefile(pdf_path, typ_path)):
        parser.error("Input and output must be different files.")

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    typst_bin = find_typst()
    for w in check_windows_font_pitfalls():
        print(f"WARN: {w}")

    # Atomic PDF compile with native dependency graph output for post-compile SVG lint
    pdf_fd, tmp_pdf_name = tempfile.mkstemp(prefix=".clean_report_", suffix=".pdf", dir=str(pdf_path.parent))
    os.close(pdf_fd)
    tmp_pdf = Path(tmp_pdf_name)

    deps_fd, tmp_deps_name = tempfile.mkstemp(prefix=".clean_report_deps_", suffix=".json", dir=str(pdf_path.parent))
    os.close(deps_fd)
    tmp_deps = Path(tmp_deps_name)

    try:
        t0 = time.perf_counter()
        cmd = [
            typst_bin,
            "compile",
            "--package-path",
            str(PACKAGES_DIR),
            "--diagnostic-format",
            "short",
            "--deps",
            str(tmp_deps),
            "--deps-format",
            "json",
            str(typ_path),
            str(tmp_pdf),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        elapsed_ms = (time.perf_counter() - t0) * 1000
        if proc.returncode != 0 or not tmp_pdf.exists() or tmp_pdf.stat().st_size == 0:
            sys.exit(f"Error: Typst compile failed (exit {proc.returncode}).\n{proc.stderr.strip()}")
        for w in filter_typst_warnings(proc.stderr):
            print(w)
        os.replace(tmp_pdf, pdf_path)
        for w in lint_svg_deps(tmp_deps, typ_path.parent):
            print(f"WARN: {w}")
    finally:
        tmp_pdf.unlink(missing_ok=True)
        tmp_deps.unlink(missing_ok=True)

    size_kb = pdf_path.stat().st_size / 1024
    print(f"OK: {pdf_path} ({size_kb:.1f} KB, {elapsed_ms:.0f} ms)")

    if args.preview:
        pdir = Path(args.preview_dir).resolve() if args.preview_dir else pdf_path.parent / "preview"
        pngs = export_previews_typst(typst_bin, typ_path, pdir, ppi=args.ppi)
        print(f"Previews: {len(pngs)} page(s) -> {pdir}")
        run_optional_audit(pdf_path)


if __name__ == "__main__":
    main()
