"""Compare two RSAKnacker latest.json runs locally.

Aggregates ok timings per (algorithm, profile, bits) as medians, reports the
speedup (previous / current), timing delta and status-count changes. A speedup
above 1.0 means the current run is faster.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from pathlib import Path
from statistics import median
from typing import Any

from benchmarks.status import STATUS_OK


def load_run(path: Path | str) -> dict[str, Any]:
    """Load and validate a latest.json payload with a results list."""
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"could not read run JSON {path}: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise ValueError(f"{path}: expected a JSON object with a results list")
    for index, row in enumerate(payload["results"]):
        if not isinstance(row, dict):
            raise ValueError(f"{path}: results[{index}] is not an object")
        for field in ("algorithm", "profile", "status"):
            if not isinstance(row.get(field), str):
                raise ValueError(f"{path}: results[{index}].{field} must be a string")
        if not isinstance(row.get("bits"), int):
            raise ValueError(f"{path}: results[{index}].bits must be an integer")
        elapsed = row.get("elapsed_sec")
        if not isinstance(elapsed, (int, float)) or isinstance(elapsed, bool):
            raise ValueError(f"{path}: results[{index}].elapsed_sec must be a number")
    return payload


def _aggregate(payload: dict[str, Any]) -> dict[tuple[str, str, int], dict[str, Any]]:
    buckets: dict[tuple[str, str, int], dict[str, Any]] = {}
    for row in payload["results"]:
        key = (row["algorithm"], row["profile"], row["bits"])
        entry = buckets.setdefault(key, {"statuses": {}, "times": []})
        status = row["status"]
        entry["statuses"][status] = entry["statuses"].get(status, 0) + 1
        if status == STATUS_OK:
            entry["times"].append(float(row["elapsed_sec"]))
    result: dict[tuple[str, str, int], dict[str, Any]] = {}
    for key, entry in buckets.items():
        times = entry["times"]
        result[key] = {
            "median_sec": round(median(times), 6) if times else None,
            "statuses": dict(sorted(entry["statuses"].items())),
        }
    return result


def _timing_change(old_median: float | None, new_median: float | None) -> tuple[float | None, float | None]:
    if old_median is None or new_median is None or new_median <= 0:
        return None, None
    return round(new_median - old_median, 6), round(old_median / new_median, 6)


def compare_runs(previous: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
    """Return one comparison row per (algorithm, profile, bits) key."""
    before = _aggregate(previous)
    after = _aggregate(current)
    empty: dict[str, Any] = {"median_sec": None, "statuses": {}}
    rows: list[dict[str, Any]] = []
    for key in sorted(set(before) | set(after)):
        old = before.get(key, empty)
        new = after.get(key, empty)
        old_median = old["median_sec"]
        new_median = new["median_sec"]
        delta, speedup = _timing_change(old_median, new_median)
        rows.append(
            {
                "algorithm": key[0],
                "profile": key[1],
                "bits": key[2],
                "previous_median_sec": old_median,
                "current_median_sec": new_median,
                "delta_sec": delta,
                "speedup": speedup,
                "previous_statuses": old["statuses"],
                "current_statuses": new["statuses"],
                "status_changed": old["statuses"] != new["statuses"],
            }
        )
    return rows


def summarize(rows: Iterable[dict[str, Any]]) -> dict[str, int]:
    """Count keys, comparable speedups and status changes for comparison rows."""
    rows = list(rows)
    speedups = [row["speedup"] for row in rows if row["speedup"] is not None]
    return {
        "keys": len(rows),
        "comparable": len(speedups),
        "faster": sum(1 for value in speedups if value > 1.0),
        "slower": sum(1 for value in speedups if value < 1.0),
        "equal": sum(1 for value in speedups if value == 1.0),
        "status_changes": sum(1 for row in rows if row["status_changed"]),
    }


def build_report(previous_path: Path | str, current_path: Path | str) -> dict[str, Any]:
    """Load two runs and return the full comparison report payload."""
    previous = load_run(previous_path)
    current = load_run(current_path)
    rows = compare_runs(previous, current)
    return {
        "previous": str(previous_path),
        "current": str(current_path),
        "summary": summarize(rows),
        "rows": rows,
    }


def _status_text(statuses: dict[str, int]) -> str:
    if not statuses:
        return "—"
    return ", ".join(f"{status}×{count}" for status, count in statuses.items())


def _format_optional(value: float | None, spec: str, suffix: str = "") -> str:
    return f"{value:{spec}}{suffix}" if value is not None else "—"


def format_table(report: dict[str, Any]) -> str:
    """Format a comparison report as a plain-text table."""
    summary = report["summary"]
    lines = [
        f"Vergleich: alt={report['previous']} -> neu={report['current']}",
        (
            f"Schlüssel: {summary['keys']} | vergleichbar: {summary['comparable']} | "
            f"schneller: {summary['faster']} | langsamer: {summary['slower']} | "
            f"gleich: {summary['equal']} | Status-Änderungen: {summary['status_changes']}"
        ),
        "",
        "Algorithm | Profil | Bits | Alt (s) | Neu (s) | Speedup | Delta (s) | Status alt -> neu",
        "---|---|---|---|---|---|---|---",
    ]
    for row in report["rows"]:
        old = row["previous_median_sec"]
        new = row["current_median_sec"]
        speedup = row["speedup"]
        delta = row["delta_sec"]
        old_text = _format_optional(old, ".2f")
        new_text = _format_optional(new, ".2f")
        speedup_text = _format_optional(speedup, ".2f", "×")
        delta_text = _format_optional(delta, "+.2f")
        marker = " *" if row["status_changed"] else ""
        status_text = f"{_status_text(row['previous_statuses'])} -> {_status_text(row['current_statuses'])}{marker}"
        lines.append(
            f"`{row['algorithm']}` | `{row['profile']}` | {row['bits']} | "
            f"{old_text} | {new_text} | {speedup_text} | {delta_text} | {status_text}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run the comparison CLI and return 0 on success or exit 2 on input errors."""
    parser = argparse.ArgumentParser(description="Compare two RSAKnacker latest.json runs (speedup and status diff).")
    parser.add_argument("previous", help="path to the earlier latest.json")
    parser.add_argument("current", help="path to the newer latest.json")
    parser.add_argument("--json", action="store_true", help="print the comparison as JSON")
    args = parser.parse_args(argv)
    try:
        report = build_report(args.previous, args.current)
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(format_table(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
