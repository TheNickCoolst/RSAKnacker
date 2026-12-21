from __future__ import annotations

import math
import re
from pathlib import Path

from scripts.generate_report import (
    REPORT_CURVE_POINTS,
    REPORT_EXPECTED_OK,
    REPORT_MAX_BITS,
    REPORT_MAX_FAILED,
    REPORT_MAX_SPEEDUP,
    REPORT_MIN_ALGORITHMS,
    REPORT_TOTAL_CASES,
)

ROOT = Path(__file__).parents[1]
REPORT = ROOT / "REPORT.md"


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    rest = text[start + len(heading) :]
    next_heading = rest.find("\n## ")
    if next_heading == -1:
        return rest
    return rest[:next_heading]


def test_report_exists_and_has_expected_header() -> None:
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert re.search(r"- \*\*Timestamp \(UTC\):\*\* \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} UTC", text)
    assert re.search(r"- \*\*Hardware:\*\* Python \d+\.\d+\.\d+ \| `[^`]+` \| \*\*\d+ CPU Cores\*\*", text)
    assert re.search(
        r"- \*\*Config:\*\* Preset=`quick` \| Bits=`32,40,48,56` \| Samples/Bit=`5` \| Timeout=`30(?:\.0)?s`",
        text,
    )
    assert re.search(r"- \*\*Runner:\*\* 1\.2\.0 \| \*\*Status:\*\* \d+ ok, \d+ timeout, \d+ failed, \d+ error", text)


def test_report_status_counts_are_consistent() -> None:
    text = REPORT.read_text(encoding="utf-8")
    match = re.search(r"\*\*Status:\*\* (\d+) ok, (\d+) timeout, (\d+) failed, (\d+) error", text)
    assert match is not None
    ok_count, timeout_count, failed_count, error_count = (int(value) for value in match.groups())
    assert ok_count + timeout_count + failed_count + error_count == REPORT_TOTAL_CASES
    assert timeout_count == 0
    assert error_count == 0
    assert 0 <= failed_count <= REPORT_MAX_FAILED

    failed_section = _section(text, "## ❌ Fehlgeschlagene Fälle")
    failed_rows = [
        line
        for line in failed_section.splitlines()
        if line.startswith("|") and not line.startswith("|---") and "Algorithm |" not in line
    ]
    assert len(failed_rows) == failed_count


def test_report_percentiles_are_ordered_and_in_range() -> None:
    text = REPORT.read_text(encoding="utf-8")
    section = _section(text, "## ⏱️ Runtime Percentiles (median / p50 / p95)")
    pattern = re.compile(r"^\| `([^`]+)` \| (\d+) \| ([\d.]+) s \| ([\d.]+) s \|$")
    rows: list[re.Match[str]] = []
    for line in section.splitlines():
        match = pattern.match(line)
        if match is not None:
            rows.append(match)
    assert len(rows) >= REPORT_MIN_ALGORITHMS
    total_ok = 0
    for match in rows:
        ok_runs = int(match.group(2))
        median = float(match.group(3))
        p95 = float(match.group(4))
        assert 0 <= ok_runs <= 20
        assert median >= 0.0
        assert p95 >= 0.0
        assert median <= p95 + 1e-9
        total_ok += ok_runs
    assert total_ok == REPORT_EXPECTED_OK


def test_report_leaderboard_values_are_plausible() -> None:
    text = REPORT.read_text(encoding="utf-8")
    section = _section(text, "## 🏆 Algorithm Leaderboard")
    pattern = re.compile(
        r"^\| #\d+ \| `([^`]+)` \| [^|]+ \| \*\*(\d+)-bit\*\* \| (\d+) \| (\d+) \| \*\*([\d.]+)×\*\* \|$"
    )
    rows: list[re.Match[str]] = []
    for line in section.splitlines():
        match = pattern.match(line)
        if match is not None:
            rows.append(match)
    assert len(rows) >= REPORT_MIN_ALGORITHMS
    for match in rows:
        max_bits = int(match.group(2))
        wins = int(match.group(3))
        timeouts = int(match.group(4))
        speedup = float(match.group(5))
        assert max_bits == REPORT_MAX_BITS
        assert wins >= 0
        assert timeouts >= 0
        assert math.isfinite(speedup)
        assert 0.0 < speedup < REPORT_MAX_SPEEDUP


def test_report_curve_values_are_non_negative() -> None:
    text = REPORT.read_text(encoding="utf-8")
    match = re.search(r"line \[([0-9., ]+)\]", text)
    assert match is not None
    values = [float(part.strip()) for part in match.group(1).split(",") if part.strip()]
    assert len(values) == REPORT_CURVE_POINTS
    assert all(value >= 0.0 for value in values)
