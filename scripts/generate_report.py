#!/usr/bin/env python3
"""Generate REPORT.md from a reproducible benchmark run.

The script runs the project's benchmark runner with a fixed seed and at least
five samples per bit size, then copies the generated Markdown summary to
REPORT.md. No numbers are written by hand.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "results"
REPORT_PATH = ROOT / "REPORT.md"


def main() -> int:
    command = [
        sys.executable,
        "-m",
        "benchmarks.runner",
        "--preset",
        "quick",
        "--samples",
        "5",
        "--seed",
        "42",
        "--timeout",
        "30",
        "--lang",
        "de",
        "--output-dir",
        str(OUTPUT_DIR),
        "--quiet",
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    summary = OUTPUT_DIR / "summary.md"
    if not summary.is_file():
        raise SystemExit(f"expected report not found: {summary}")
    shutil.copyfile(summary, REPORT_PATH)
    print(f"Wrote {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
