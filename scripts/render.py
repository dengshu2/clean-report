#!/usr/bin/env python3
"""
clean-report — Headless Chrome/Edge PDF renderer and page preview exporter.

Usage:
  python3 render.py report.html -o report.pdf
  python3 render.py report.html -o report.pdf --preview
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
import tempfile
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


def export_previews(pdf_path: Path, preview_dir: Path, scale: float = 1.5) -> int:
    preview_dir.mkdir(parents=True, exist_ok=True)
    # Remove stale page previews from prior renders
    for stale in preview_dir.glob("page_*.png"):
        stale.unlink(missing_ok=True)

    uv = shutil.which("uv")
    code = (
        "import os, sys, pypdfium2 as pdfium; "
        "pdf_path, out_dir, scale = sys.argv[1], sys.argv[2], float(sys.argv[3]); "
        "pdf = pdfium.PdfDocument(pdf_path); "
        "n = len(pdf); "
        "[pdf[i].render(scale=scale).to_pil().save(os.path.join(out_dir, f'page_{i+1}.png')) for i in range(n)]; "
        "print(n)"
    )
    if uv:
        cmd = [
            uv,
            "run",
            "--no-project",
            "--with",
            "pypdfium2",
            "--with",
            "pillow",
            "python",
            "-c",
            code,
            str(pdf_path),
            str(preview_dir),
            str(scale),
        ]
    else:
        cmd = [sys.executable, "-c", code, str(pdf_path), str(preview_dir), str(scale)]

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        sys.exit(
            "Error: preview export failed (install `uv` or `pypdfium2` + `pillow` to enable --preview).\n"
            f"{proc.stderr.strip()}"
        )
    return int(proc.stdout.strip().splitlines()[-1])


def main():
    parser = argparse.ArgumentParser(description="Render editorial HTML to PDF via Headless Chrome.")
    parser.add_argument("html", help="Input HTML file")
    parser.add_argument("-o", "--output", help="Output PDF path (defaults to <html_stem>.pdf)")
    parser.add_argument("--preview", action="store_true", help="Also export PNG previews of every page")
    parser.add_argument("--preview-dir", help="Directory for preview PNGs (default: <output_dir>/preview)")
    args = parser.parse_args()

    html_path = Path(args.html).resolve()
    if not html_path.exists():
        sys.exit(f"Error: HTML file not found: {html_path}")

    pdf_path = Path(args.output).resolve() if args.output else html_path.with_suffix(".pdf")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    browser = find_browser()

    # Render to a temporary file first, then atomically replace target to avoid false positives from stale PDFs
    fd, tmp_name = tempfile.mkstemp(prefix=".clean_report_", suffix=".pdf", dir=str(pdf_path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)

    try:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={tmp_path}",
            html_path.as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0 or not tmp_path.exists() or tmp_path.stat().st_size == 0:
            sys.exit(f"Error: PDF render failed (exit {proc.returncode}).\n{proc.stderr.strip()}")
        os.replace(tmp_path, pdf_path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)

    size_kb = pdf_path.stat().st_size / 1024
    print(f"OK: {pdf_path} ({size_kb:.1f} KB)")

    if args.preview:
        pdir = Path(args.preview_dir).resolve() if args.preview_dir else pdf_path.parent / "preview"
        pages = export_previews(pdf_path, pdir)
        print(f"Previews: {pages} page(s) -> {pdir}")


if __name__ == "__main__":
    main()
