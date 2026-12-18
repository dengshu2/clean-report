#!/usr/bin/env python3
"""
clean-report v0.1.0 — Zero-dependency Headless Chrome/Edge PDF renderer.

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
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ],
}


def find_browser() -> str:
    env_bin = os.environ.get("CLEAN_REPORT_BROWSER")
    if env_bin and Path(env_bin).exists():
        return env_bin

    sys_name = platform.system()
    for cand in BROWSER_CANDIDATES.get(sys_name, []):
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
    uv = shutil.which("uv")
    code = (
        "import pypdfium2 as pdfium, sys; "
        f"pdf = pdfium.PdfDocument(r'{pdf_path}'); "
        "print(len(pdf)); "
        f"[pdf[i].render(scale={scale}).to_pil().save(r'{preview_dir}' + f'/page_{{i+1}}.png') for i in range(len(pdf))]"
    )
    if uv:
        cmd = [uv, "run", "--with", "pypdfium2", "python3", "-c", code]
    else:
        cmd = [sys.executable, "-c", code]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print("Warning: preview export skipped (install uv or pypdfium2 to enable --preview).", file=sys.stderr)
        return -1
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
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not pdf_path.exists():
        sys.exit(f"Error: PDF render failed (exit {proc.returncode}).\n{proc.stderr}")

    size_kb = pdf_path.stat().st_size / 1024
    print(f"OK: {pdf_path} ({size_kb:.1f} KB)")

    if args.preview:
        pdir = Path(args.preview_dir).resolve() if args.preview_dir else pdf_path.parent / "preview"
        pages = export_previews(pdf_path, pdir)
        if pages > 0:
            print(f"Previews: {pages} page(s) -> {pdir}")


if __name__ == "__main__":
    main()
