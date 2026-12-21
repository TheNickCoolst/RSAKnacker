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

# Reproducible run parameters.
REPORT_PRESET = "quick"
REPORT_BITS = "32,40,48,56"
REPORT_SAMPLES = 5
REPORT_SEED = 42
REPORT_TIMEOUT = 30.0
REPORT_LANG = "de"

# Tolerance and consistency limits consumed by tests/test_report.py.
REPORT_TOTAL_CASES = 420  # 21 algorithms * 4 bit sizes * 5 samples
REPORT_EXPECTED_OK = 419
REPORT_MAX_FAILED = 5
REPORT_MAX_BITS = 56
REPORT_MIN_ALGORITHMS = 20
REPORT_MAX_SPEEDUP = 1000.0
REPORT_CURVE_POINTS = 4


def main() -> int:
    command = [
        sys.executable,
        "-m",
        "benchmarks.runner",
        "--preset",
        REPORT_PRESET,
        "--samples",
        str(REPORT_SAMPLES),
        "--seed",
        str(REPORT_SEED),
        "--timeout",
        str(REPORT_TIMEOUT),
        "--lang",
        REPORT_LANG,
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
