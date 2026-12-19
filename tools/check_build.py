"""Checks a built Label Printer: the program opens its window, puts two rows in,
waits for the label to be shown, and saves the PDF (web/app.py, ``check``).

    python tools/check_build.py dist/Label-Printer/Label-Printer.exe
    python tools/check_build.py "dist/Label Printer.app/Contents/MacOS/Label-Printer"

The settings are the check's own, so it changes nothing outside the folder it
works in. The PDF and a picture of it are saved as build/check.pdf and .png.
"""

import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pypdfium2

BUILD = Path(__file__).resolve().parent.parent / "build"
EXPECTED = ("Vika spisebordsstol, egetræ", "999,-", "450,-", "KØBT SOM BESET", "1234")


def check(program: Path, timeout: float) -> str:
    """Run it; returns what went wrong, or "" when it works."""
    pdf = BUILD / "check.pdf"
    BUILD.mkdir(exist_ok=True)
    pdf.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        started = time.monotonic()
        try:
            result = subprocess.run(
                [program, "--check", pdf],
                env={**os.environ, "APPDATA": folder},  # used on a Mac too, see system.data_dir
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return f"it was still running after {timeout:.0f} seconds"
        log = "\n".join(file.read_text(encoding="utf-8") for file in Path(folder).rglob("label-printer.log"))
        if result.returncode or not pdf.exists():
            return f"it closed with code {result.returncode}\n{log}"
        print(f"PDF after {time.monotonic() - started:.0f} seconds")
    document = pypdfium2.PdfDocument(pdf)
    try:
        page = document[0]
        page.render(scale=1).to_pil().save(BUILD / "check.png")
        text = page.get_textpage().get_text_range()
        missing = [part for part in EXPECTED if part not in text]
        if len(document) != 1 or missing:
            return f"{len(document)} pages, without {missing}: {text!r}"
    finally:
        document.close()
    return ""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("program", type=Path)
    parser.add_argument("--timeout", type=float, default=180)
    args = parser.parse_args()
    problem = check(args.program.resolve(), args.timeout)
    print(f"FAILED: {problem}" if problem else "OK")
    if problem and os.environ.get("GITHUB_ACTIONS"):  # also on the run's page
        print("::error::" + problem.replace("%", "%25").replace("\r", "").replace("\n", "%0A"))
    sys.exit(bool(problem))


if __name__ == "__main__":
    main()
