"""Build a PR benchmark diff against a baseline and warn about regressions.

Reads two ``latest.json`` files, computes the same comparison rows as
``benchmarks.compare_runs`` and renders a Markdown comment with a stable
marker. Slow cases and worse statuses are reported as GitHub Actions warnings
(``::warning::``) without failing the job.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from benchmarks.compare_runs import _format_optional, _status_text, compare_runs, load_run, summarize
from benchmarks.status import STATUS_ERROR, STATUS_FAILED, STATUS_OK, STATUS_TIMEOUT

COMMENT_MARKER = "<!-- rsa-benchmark-diff -->"
_BAD_STATUSES = (STATUS_TIMEOUT, STATUS_FAILED, STATUS_ERROR)


def _status_regressed(previous: dict[str, int], current: dict[str, int]) -> bool:
    previous_ok = previous.get(STATUS_OK, 0)
    current_ok = current.get(STATUS_OK, 0)
    previous_bad = sum(previous.get(status, 0) for status in _BAD_STATUSES)
    current_bad = sum(current.get(status, 0) for status in _BAD_STATUSES)
    return current_ok < previous_ok or current_bad > previous_bad


def find_regressions(
    rows: list[dict[str, Any]],
    *,
    threshold: float = 2.0,
    min_baseline_sec: float = 0.005,
) -> list[dict[str, Any]]:
    """Return rows slower than ``threshold`` times the baseline or with a worse status."""
    regressions: list[dict[str, Any]] = []
    for row in rows:
        old = row["previous_median_sec"]
        new = row["current_median_sec"]
        slowdown: float | None = None
        reason: str | None = None
        if old is not None and new is not None and old >= min_baseline_sec and old > 0 and new / old >= threshold:
            slowdown = round(new / old, 2)
            reason = "timing"
        elif row["status_changed"] and _status_regressed(row["previous_statuses"], row["current_statuses"]):
            reason = "status"
        if reason is not None:
            regressions.append(
                {
                    "algorithm": row["algorithm"],
                    "profile": row["profile"],
                    "bits": row["bits"],
                    "previous_median_sec": old,
                    "current_median_sec": new,
                    "speedup": row["speedup"],
                    "slowdown": slowdown,
                    "reason": reason,
                }
            )
    return regressions


def format_markdown(
    previous_label: str,
    current_label: str,
    rows: list[dict[str, Any]],
    summary: dict[str, int],
    regressions: list[dict[str, Any]],
    *,
    threshold: float,
    min_baseline_sec: float,
) -> str:
    """Format the comparison as a Markdown PR comment with a stable marker."""
    lines = [
        COMMENT_MARKER,
        f"## Benchmark diff: `{previous_label}` -> `{current_label}`",
        "",
        (
            f"- Rows: {summary['keys']} | comparable: {summary['comparable']} | "
            f"faster: {summary['faster']} | slower: {summary['slower']} | "
            f"equal: {summary['equal']} | status changes: {summary['status_changes']}"
        ),
        (
            f"- Regression rule: warning when a case is at least {threshold:g}x slower than the baseline "
            f"(baseline median >= {min_baseline_sec:g}s) or its status gets worse"
        ),
        "",
    ]
    if regressions:
        lines.append(f"### ⚠️ Regression warnings ({len(regressions)})")
        lines.append("")
        for item in regressions:
            old = _format_optional(item["previous_median_sec"], ".4f", "s")
            new = _format_optional(item["current_median_sec"], ".4f", "s")
            if item["reason"] == "timing":
                detail = f"{old} -> {new} ({item['slowdown']:.2f}x slower)"
            else:
                detail = "status became worse"
            lines.append(f"- `{item['algorithm']}` ({item['profile']}, {item['bits']}-bit): {detail}")
    else:
        lines.append("No performance regressions detected.")
    lines.extend(
        [
            "",
            "| Algorithm | Profile | Bits | Baseline (s) | Current (s) | Speedup | Delta (s) | Status baseline -> current |",
            "|---|---|---|---|---|---|---|---|",
        ]
    )
    for row in rows:
        old = _format_optional(row["previous_median_sec"], ".4f")
        new = _format_optional(row["current_median_sec"], ".4f")
        speedup = _format_optional(row["speedup"], ".2f", "×")
        delta = _format_optional(row["delta_sec"], "+.4f")
        marker = " *" if row["status_changed"] else ""
        statuses = f"{_status_text(row['previous_statuses'])} -> {_status_text(row['current_statuses'])}{marker}"
        lines.append(
            f"| `{row['algorithm']}` | `{row['profile']}` | {row['bits']} | "
            f"{old} | {new} | {speedup} | {delta} | {statuses} |"
        )
    return "\n".join(lines) + "\n"


def _write_github_env(path: Path, regressions: list[dict[str, Any]]) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"regressions={len(regressions)}\n")
        handle.write(f"regression_warning={'true' if regressions else 'false'}\n")


def main(argv: list[str] | None = None) -> int:
    """Run the diff CLI and return 0 unless the input files are invalid."""
    parser = argparse.ArgumentParser(description="Build a PR benchmark diff and regression warnings.")
    parser.add_argument("previous", help="path to the baseline latest.json (for example main)")
    parser.add_argument("current", help="path to the current latest.json (for example the PR)")
    parser.add_argument("--previous-label", default="main", help="label shown for the baseline (default: main)")
    parser.add_argument("--current-label", default="PR", help="label shown for the current run (default: PR)")
    parser.add_argument("--markdown", metavar="PATH", help="write the Markdown report to PATH instead of stdout")
    parser.add_argument("--github-env", metavar="PATH", help="append regressions and regression_warning to this file")
    parser.add_argument(
        "--threshold", type=float, default=2.0, help="slowdown factor that triggers a warning (default: 2.0)"
    )
    parser.add_argument(
        "--min-baseline",
        type=float,
        default=0.005,
        help="skip timing warnings when the baseline median is below this many seconds (default: 0.005)",
    )
    args = parser.parse_args(argv)
    if args.threshold < 1.0:
        parser.error("--threshold must be >= 1.0")
    if args.min_baseline < 0:
        parser.error("--min-baseline must be >= 0")

    try:
        previous = load_run(args.previous)
        current = load_run(args.current)
    except ValueError as exc:
        parser.error(str(exc))
    rows = compare_runs(previous, current)
    summary = summarize(rows)
    regressions = find_regressions(rows, threshold=args.threshold, min_baseline_sec=args.min_baseline)
    markdown = format_markdown(
        args.previous_label,
        args.current_label,
        rows,
        summary,
        regressions,
        threshold=args.threshold,
        min_baseline_sec=args.min_baseline,
    )
    if args.markdown:
        Path(args.markdown).write_text(markdown, encoding="utf-8")
    else:
        print(markdown, end="")
    if args.github_env:
        _write_github_env(Path(args.github_env), regressions)
    for item in regressions:
        location = f"{item['algorithm']} ({item['profile']}, {item['bits']}-bit)"
        if item["reason"] == "timing":
            detail = (
                f"{item['previous_median_sec']:.4f}s -> {item['current_median_sec']:.4f}s "
                f"({item['slowdown']:.2f}x slower)"
            )
            print(f"::warning title=Benchmark regression::{location}: {detail}")
        else:
            print(f"::warning title=Benchmark status regression::{location}: status became worse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
