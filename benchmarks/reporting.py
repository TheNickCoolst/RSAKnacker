"""Report formatting, statistics and output helpers for the benchmark runner."""

from __future__ import annotations

import csv
import io
import math
import os
import platform
import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

from algorithms import ALGORITHMS
from benchmarks.status import (
    FAILED_STATUSES,
    STATUS_ERROR,
    STATUS_FAILED,
    STATUS_OK,
    STATUS_TIMEOUT,
    STATUSES,
)

RUNNER_VERSION = "1.2.0"
JSON_SCHEMA_VERSION = 1
TABLE_DECIMALS = 2
_SECONDS_PER_YEAR = 31_557_600.0


@dataclass
class CaseResult:
    """One measured factorization case and its result fields."""

    algorithm: str
    category: str
    profile: str
    bits: int
    sample_index: int
    n: str
    status: str  # one of STATUSES
    elapsed_sec: float
    factors: list[str] | None = None
    error: str | None = None
    run_index: int = 1
    peak_rss_kb: int | None = None


@lru_cache(maxsize=16)
def _decimal(value: int) -> str:
    # Only reuse the decimal spelling of individual numbers in repeated reports.
    return str(value)


def _percentile(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * pct / 100.0
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (rank - lo)


def _median(values: list[float]) -> float:
    return _percentile(values, 50.0)


def _runtime_statistics(results: list[CaseResult]) -> dict[str, dict[str, float | int]]:
    stats: dict[str, dict[str, float | int]] = {}
    for algo in sorted({r.algorithm for r in results}):
        times = [r.elapsed_sec for r in results if r.algorithm == algo and r.status == STATUS_OK]
        if not times:
            continue
        median = _percentile(times, 50.0)
        stats[algo] = {
            "ok_count": len(times),
            "median_sec": round(median, 6),
            "p50_sec": round(median, 6),
            "p95_sec": round(_percentile(times, 95.0), 6),
        }
    return stats


def _count_status(results: list[CaseResult], status: str, algorithm: str | None = None) -> int:
    return sum(
        1 for result in results if result.status == status and (algorithm is None or result.algorithm == algorithm)
    )


def _status_counts(results: list[CaseResult]) -> dict[str, int]:
    """Count results per status, including a zero entry for every known status."""
    counts = dict.fromkeys(STATUSES, 0)
    for result in results:
        counts[result.status] = counts.get(result.status, 0) + 1
    return counts


def _count_failed(results: list[CaseResult], algorithm: str | None = None) -> int:
    return sum(
        1
        for result in results
        if result.status in FAILED_STATUSES and (algorithm is None or result.algorithm == algorithm)
    )


def _subset_results(results: list[CaseResult], profile: str, bits: int, algorithm: str) -> list[CaseResult]:
    return [
        result
        for result in results
        if result.profile == profile and result.bits == bits and result.algorithm == algorithm
    ]


def _shorten_n(value: str, head: int = 8, tail: int = 8) -> str:
    if len(value) <= head + tail:
        return value
    return f"{value[:head]}...{value[-tail:]}"


def _shorten_error(message: str) -> str:
    return re.sub(r"\d{17,}", lambda match: _shorten_n(match.group(0)), message)


def _format_table_duration(seconds: float) -> str:
    return f"{seconds:.{TABLE_DECIMALS}f} s"


def _log10_years(log2_sec: float) -> float:
    return (log2_sec * math.log10(2.0)) - math.log10(_SECONDS_PER_YEAR)


def _format_log10_years(log10_years: float, decimals: int) -> str:
    suffix = " (🌌)" if log10_years >= 12 else ""
    return f"~10^{log10_years:.{decimals}f} yr{suffix}"


def _format_table_estimate(log2_sec: float) -> str:
    if log2_sec < 40:
        return f"{2.0**log2_sec:.{TABLE_DECIMALS}f} s"
    return _format_log10_years(_log10_years(log2_sec), TABLE_DECIMALS)


def _format_duration(seconds: float) -> str:
    if seconds < 0.001:
        return f"{seconds * 1_000_000:.0f} µs"
    if seconds < 1.0:
        return f"{seconds * 1_000:.2f} ms"
    if seconds < 60.0:
        return f"{seconds:.3f} s"
    if seconds < 3600.0:
        return f"{seconds / 60.0:.1f} min"
    if seconds < 86400.0:
        return f"{seconds / 3600.0:.1f} h"
    days = seconds / 86400.0
    if days < 365.25:
        return f"{days:.1f} d"
    years = days / 365.25
    if years < 1e6:
        return f"{years:,.1f} yr"
    return f"{years:.2e} yr"


def _fit_log2_linear(xs: list[float], ys_sec: list[float]) -> tuple[float, float] | None:
    if len(xs) < 2:
        return None
    ys = [math.log2(max(y, 1e-7)) for y in ys_sec]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    denom = sum((x - mx) ** 2 for x in xs)
    if denom <= 0:
        return None
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / denom
    intercept = my - slope * mx
    return slope, intercept


def _format_extrapolated_log2(log2_sec: float) -> str:
    if log2_sec < 40:
        return _format_duration(2.0**log2_sec)
    return _format_log10_years(_log10_years(log2_sec), 1)


def _compare_results(current: list[CaseResult], previous: list[dict]) -> list[dict]:
    def medians(entries: list[dict]) -> dict[tuple[str, str, int], float]:
        buckets: dict[tuple[str, str, int], list[float]] = {}
        for entry in entries:
            if entry.get("status") != STATUS_OK:
                continue
            key = (str(entry.get("algorithm")), str(entry.get("profile")), int(entry.get("bits", 0)))
            buckets.setdefault(key, []).append(float(entry.get("elapsed_sec", 0.0)))
        return {key: _median(values) for key, values in buckets.items()}

    current_map = medians([vars(result) for result in current])
    previous_map = medians(previous)
    rows: list[dict] = []
    for key in sorted(set(current_map) | set(previous_map)):
        cur = current_map.get(key)
        prev = previous_map.get(key)
        delta = round(cur - prev, 6) if cur is not None and prev is not None else None
        factor = round(cur / prev, 6) if cur is not None and prev is not None and prev > 0 else None
        rows.append(
            {
                "algorithm": key[0],
                "profile": key[1],
                "bits": key[2],
                "previous_sec": round(prev, 6) if prev is not None else None,
                "current_sec": round(cur, 6) if cur is not None else None,
                "delta_sec": delta,
                "factor": factor,
            }
        )
    return rows


_REPORT_STRINGS: dict[str, tuple[str, str]] = {
    "legend": (
        "Legende: ✅ alle Beispiele ok · ⚠️ nur ein Teil der Beispiele ok · ⏱️ Timeout · ❌ failed oder error",
        "Legend: ✅ all samples ok · ⚠️ only some samples ok · ⏱️ timeout · ❌ failed or error",
    ),
    "lab_warning": (
        "> **2048-Bit-Labortest** – `close_primes` verwendet absichtlich sehr nahe Primzahlen. "
        "Die Ergebnisse sind nicht auf reguläre RSA-2048-Schlüssel übertragbar.",
        "> **2048-bit lab test** – `close_primes` deliberately uses very close primes. "
        "The results do not transfer to regular RSA-2048 keys.",
    ),
    "failed_cases": ("## ❌ Fehlgeschlagene Fälle", "## ❌ Failed Cases"),
    "profile": ("Profil", "Profile"),
    "leaderboard": ("## 🏆 Algorithm Leaderboard", "## 🏆 Algorithm Leaderboard"),
    "percentiles": ("## ⏱️ Runtime Percentiles (median / p50 / p95)", "## ⏱️ Runtime Percentiles (median / p50 / p95)"),
    "timeout_counts": ("## ⏱️ Timeout Counts", "## ⏱️ Timeout Counts"),
    "comparison": ("## 🔀 Vergleich mit vorherigem Lauf", "## 🔀 Comparison with Previous Run"),
    "no_comparison": ("*Keine vergleichbaren Fälle.*", "*No comparable cases.*"),
    "profile_section": ("## 📊 Profil: `{profile}`", "## 📊 Profile: `{profile}`"),
    "curve": ("## 📈 Fastest Runtime Curve (`{profile}`)", "## 📈 Fastest Runtime Curve (`{profile}`)"),
    "curve_title": ("Fastest Factorization Time (ms) — {profile}", "Fastest Factorization Time (ms) — {profile}"),
    "y_axis_time": ("Time (ms)", "Time (ms)"),
    "scaling": (
        "## 🔮 Scaling & RSA-2048 Extrapolation (`{profile}`)",
        "## 🔮 Scaling & RSA-2048 Extrapolation (`{profile}`)",
    ),
    "extrapolation_note": (
        "*Log-lineare Modellrechnung für das Testprofil. Daraus lässt sich keine verlässliche Laufzeit für RSA-2048 ableiten.*",
        "*Log-linear model for the test profile. It does not give a reliable runtime for RSA-2048.*",
    ),
    "runs": (
        "**{repeat} Durchläufe** mit je {samples} Testzahlen. {passed} von {total} Ergebnissen erfolgreich geprüft.",
        "**{repeat} runs** with {samples} test numbers each. {passed} of {total} results passed verification.",
    ),
    "prep_source_fixtures": ("gespeicherte Testzahlen", "stored test numbers"),
    "prep_source_generated": ("neu erzeugte Testzahlen", "newly generated test numbers"),
    "prep_note": (
        "Einmalige Vorbereitung ({source}) dauerte {duration}. Die Tabelle zeigt die reine Faktorisierungszeit.",
        "One-time preparation ({source}) took {duration}. The table shows only the factorization time.",
    ),
    "generated": ("Erzeugt: {timestamp}", "Generated: {timestamp}"),
    "more_failed": (
        "*… und {count} weitere fehlgeschlagene Fälle.*",
        "*… and {count} more failed cases.*",
    ),
}


def _report_text(lang: str) -> dict[str, str]:
    if lang not in ("de", "en"):
        raise ValueError("lang must be 'de' or 'en'")
    index = 0 if lang == "de" else 1
    return {key: pair[index] for key, pair in _REPORT_STRINGS.items()}


def build_markdown_report(
    results: list[CaseResult],
    bit_sizes: list[int],
    algo_names: list[str],
    profiles: list[str],
    timeout: float,
    samples: int,
    preset: str | None = None,
    jobs: int = 1,
    parallel: bool = False,
    leaderboard_sort: str = "wins",
    comparison: list[dict] | None = None,
    lang: str = "de",
    generated_at: datetime | None = None,
    max_failed_rows: int | None = 20,
    leaderboard_limit: int | None = None,
) -> str:
    """Build the Markdown summary with status counts, leaderboard, tables and curve."""
    text = _report_text(lang)
    status_counts = _status_counts(results)
    generated = generated_at or datetime.now(UTC)
    if generated.tzinfo is None:
        generated = generated.replace(tzinfo=UTC)
    stamp = generated.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")

    lines: list[str] = [
        "# 🔐 RSAKnacker — Benchmark & Research Report",
        "",
        f"- **Timestamp (UTC):** {stamp}",
        f"- **Hardware:** Python {platform.python_version()} | `{platform.processor() or platform.machine() or 'unknown'}` | **{os.cpu_count() or 1} CPU Cores**",
        f"- **Config:** {f'Preset=`{preset}` | ' if preset else ''}"
        f"{f'Parallel=`{jobs} workers` (timings may be distorted) | ' if parallel else ''}"
        f"Bits=`{','.join(map(str, bit_sizes))}` | Samples/Bit=`{samples}` | Timeout=`{timeout}s`",
        f"- **Runner:** {RUNNER_VERSION} | **Status:** {status_counts[STATUS_OK]} ok, "
        f"{status_counts[STATUS_TIMEOUT]} timeout, {status_counts[STATUS_FAILED]} failed, "
        f"{status_counts[STATUS_ERROR]} error",
        "",
        text["legend"],
        "",
    ]

    if "close_primes" in profiles and 2048 in bit_sizes:
        lines.extend([text["lab_warning"], ""])

    avg_map: dict[tuple[str, str, int], float] = {}
    for prof in profiles:
        for algo in algo_names:
            for bits in bit_sizes:
                subset = _subset_results(results, prof, bits, algo)
                if subset and all(r.status == STATUS_OK for r in subset):
                    avg_map[(prof, algo, bits)] = _median([r.elapsed_sec for r in subset])

    failed_cases = [r for r in results if r.status in FAILED_STATUSES]
    if failed_cases:
        shown_failed = failed_cases if max_failed_rows is None else failed_cases[:max_failed_rows]
        lines.append(text["failed_cases"])
        lines.append("")
        lines.append(f"| Algorithm | {text['profile']} | Bits | Sample | N | Status | Error |")
        lines.append("|---|---|---|---|---|---|---|")
        for r in shown_failed:
            err = _shorten_error(r.error or "").replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| `{r.algorithm}` | `{r.profile}` | {r.bits}-bit | #{r.sample_index} "
                f"| `{_shorten_n(r.n)}` | `{r.status}` | {err} |"
            )
        if len(shown_failed) < len(failed_cases):
            lines.append("")
            lines.append(text["more_failed"].format(count=len(failed_cases) - len(shown_failed)))
        lines.append("")

    lines.append(text["leaderboard"])
    lines.append("")
    lines.append(
        "| Rank | Algorithm | Type | Max Bits Factored (test data) | Wins | Timeouts | Avg Speedup vs `pollard_rho` |"
    )
    lines.append("|---|---|---|---|---|---|---|")

    timeout_counts = {algo: _count_status(results, STATUS_TIMEOUT, algo) for algo in algo_names}
    algo_stats = []
    for algo in algo_names:
        cat = ALGORITHMS[algo].category
        solved_bits = [b for (p, a, b) in avg_map if a == algo]
        max_bits = max(solved_bits) if solved_bits else 0
        timeouts_count = timeout_counts[algo]

        wins = 0
        speedups: list[float] = []
        for prof in profiles:
            for bits in bit_sizes:
                t_algo = avg_map.get((prof, algo, bits))
                if t_algo is None:
                    continue
                all_times = [avg_map[(prof, a, bits)] for a in algo_names if (prof, a, bits) in avg_map]
                if all_times and t_algo == min(all_times):
                    wins += 1
                t_base = avg_map.get((prof, "pollard_rho", bits))
                if t_base and t_algo > 0:
                    speedups.append(t_base / t_algo)

        geo_speedup = math.exp(sum(math.log(s) for s in speedups) / len(speedups)) if speedups else 0.0
        algo_stats.append((max_bits, wins, geo_speedup, algo, cat, timeouts_count))

    if leaderboard_sort == "max_bits":
        algo_stats.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    else:
        algo_stats.sort(key=lambda item: (item[1], item[2], item[0]), reverse=True)
    if leaderboard_limit is not None:
        algo_stats = algo_stats[:leaderboard_limit]
    for rank, (max_bits, wins, speedup, algo, cat, timeouts_count) in enumerate(algo_stats, start=1):
        badge = "🧪 IDEA" if cat == "idea" else "📏 BASE"
        sp_str = f"**{speedup:.{TABLE_DECIMALS}f}×**" if speedup > 0 else "—"
        mb_str = f"**{max_bits}-bit**" if max_bits > 0 else "—"
        lines.append(f"| #{rank} | `{algo}` | {badge} | {mb_str} | {wins} | {timeouts_count} | {sp_str} |")

    lines.append("")

    statistics = _runtime_statistics(results)
    if statistics:
        lines.append(text["percentiles"])
        lines.append("")
        lines.append("| Algorithm | OK Runs | Median (p50) | p95 |")
        lines.append("|---|---|---|---|")
        ordered_algos = [a for a in algo_names if a in statistics]
        ordered_algos += [a for a in statistics if a not in ordered_algos]
        for algo in ordered_algos:
            stat = statistics[algo]
            lines.append(
                f"| `{algo}` | {stat['ok_count']} "
                f"| {_format_table_duration(float(stat['median_sec']))} "
                f"| {_format_table_duration(float(stat['p95_sec']))} |"
            )
        lines.append("")

    if any(timeout_counts.values()):
        labels = ", ".join(f'"{algo}"' for algo in algo_names)
        bars = ", ".join(str(timeout_counts[algo]) for algo in algo_names)
        lines.extend(
            [
                text["timeout_counts"],
                "",
                "```mermaid",
                "xychart-beta",
                '    title "Timeout Counts per Algorithm"',
                f"    x-axis [{labels}]",
                '    y-axis "Timeouts"',
                f"    bar [{bars}]",
                "```",
                "",
            ]
        )

    if comparison is not None:
        lines.extend([text["comparison"], ""])
        if not comparison:
            lines.extend([text["no_comparison"], ""])
        else:
            lines.append(f"| Algorithm | {text['profile']} | Bits | Previous | Current | Delta | Factor |")
            lines.append("|---|---|---|---|---|---|---|")
            for row in comparison:
                prev_s = row.get("previous_sec")
                cur_s = row.get("current_sec")
                prev_cell = _format_table_duration(float(prev_s)) if prev_s is not None else "—"
                cur_cell = _format_table_duration(float(cur_s)) if cur_s is not None else "—"
                delta = row.get("delta_sec")
                factor = row.get("factor")
                delta_cell = f"{delta:+.{TABLE_DECIMALS}f} s" if delta is not None else "—"
                factor_cell = f"{factor:.{TABLE_DECIMALS}f}×" if factor is not None else "—"
                lines.append(
                    f"| `{row['algorithm']}` | `{row['profile']}` | {row['bits']}-bit "
                    f"| {prev_cell} | {cur_cell} | {delta_cell} | {factor_cell} |"
                )
            lines.append("")

    for prof in profiles:
        lines.append(text["profile_section"].format(profile=prof))
        lines.append("")
        header = "| Bits | " + " | ".join(f"`{name}`" for name in algo_names) + " | 🏆 Fastest |"
        sep = "|---|" + "|".join("---" for _ in algo_names) + "|---|"
        lines.append(header)
        lines.append(sep)

        for bits in bit_sizes:
            row_cells = [f"**{bits}-bit**"]
            best_algo = "—"
            best_time = float("inf")

            for algo in algo_names:
                subset = _subset_results(results, prof, bits, algo)
                ok_runs = [r for r in subset if r.status == STATUS_OK]
                timeouts = [r for r in subset if r.status == STATUS_TIMEOUT]
                failed_runs = [r for r in subset if r.status in FAILED_STATUSES]

                if ok_runs and not timeouts and not failed_runs:
                    median_t = _median([r.elapsed_sec for r in ok_runs])
                    row_cells.append(f"✅ {_format_table_duration(median_t)}")
                    if median_t < best_time:
                        best_time = median_t
                        best_algo = f"`{algo}` ({_format_table_duration(median_t)})"
                elif ok_runs:
                    median_t = _median([r.elapsed_sec for r in ok_runs])
                    counts = [f"{len(ok_runs)} ok"]
                    if timeouts:
                        counts.append(f"{len(timeouts)} timeout")
                    if failed_runs:
                        counts.append(f"{len(failed_runs)} failed/error")
                    row_cells.append(f"⚠️ {_format_table_duration(median_t)} ({', '.join(counts)})")
                elif timeouts:
                    extra = f", {len(failed_runs)} failed/error" if failed_runs else ""
                    row_cells.append(f"⏱️ >{timeout:.{TABLE_DECIMALS}f}s ({len(timeouts)} timeout{extra})")
                else:
                    row_cells.append("❌ err")

            row_cells.append(best_algo)
            lines.append("| " + " | ".join(row_cells) + " |")

        lines.append("")

    primary_prof = profiles[0]
    primary_points: list[tuple[int, float]] = []
    for prof in profiles:
        points: list[tuple[int, float]] = []
        for bits in bit_sizes:
            times = [avg_map[(prof, a, bits)] for a in algo_names if (prof, a, bits) in avg_map]
            if times:
                points.append((bits, min(times)))
        if prof == primary_prof:
            primary_points = points
        if len(points) < 2:
            continue
        x_labels = ", ".join(f'"{b}b"' for b, _ in points)
        y_ms = ", ".join(f"{t * 1000.0:.2f}" for _, t in points)
        lines.extend(
            [
                text["curve"].format(profile=prof),
                "",
                "```mermaid",
                "xychart-beta",
                f'    title "{text["curve_title"].format(profile=prof)}"',
                f"    x-axis [{x_labels}]",
                f'    y-axis "{text["y_axis_time"]}"',
                f"    line [{y_ms}]",
                "```",
                "",
            ]
        )

    if len(primary_points) < 2:
        lines.extend(["", text["generated"].format(timestamp=stamp)])
        return "\n".join(lines).rstrip() + "\n"

    lines.append(text["scaling"].format(profile=primary_prof))
    lines.append("")
    lines.append(text["extrapolation_note"])
    lines.append("")
    lines.append(
        "| Algorithm | Growth / +8 Bits | Est. RSA-128 | Est. RSA-256 | Est. RSA-512 | Est. RSA-1024 | Est. RSA-2048 |"
    )
    lines.append("|---|---|---|---|---|---|---|")

    for algo in algo_names:
        pts = [(float(b), avg_map[(primary_prof, algo, b)]) for b in bit_sizes if (primary_prof, algo, b) in avg_map]
        clean_pts = [(b, t) for b, t in pts if t >= 0.0005]
        fit_pts = clean_pts if len(clean_pts) >= 2 else pts
        fit = _fit_log2_linear([p[0] for p in fit_pts], [p[1] for p in fit_pts])
        if fit is None:
            continue
        slope, intercept = fit
        slope = max(slope, 0.05)
        growth_8 = 2.0 ** (slope * 8.0)
        ests = [_format_table_estimate(slope * target + intercept) for target in (128, 256, 512, 1024, 2048)]
        lines.append(f"| `{algo}` | **{growth_8:.{TABLE_DECIMALS}f}×** | " + " | ".join(ests) + " |")

    lines.extend(["", text["generated"].format(timestamp=stamp)])
    return "\n".join(lines).rstrip() + "\n"


def build_csv(results: list[CaseResult]) -> str:
    """Serialize case results as CSV with a fixed column order."""
    buffer = io.StringIO()
    fields = [
        "algorithm",
        "category",
        "profile",
        "bits",
        "sample_index",
        "run_index",
        "n",
        "status",
        "elapsed_sec",
        "peak_rss_kb",
        "factors",
        "error",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for result in results:
        writer.writerow(
            {
                "algorithm": result.algorithm,
                "category": result.category,
                "profile": result.profile,
                "bits": result.bits,
                "sample_index": result.sample_index,
                "run_index": result.run_index,
                "n": result.n,
                "status": result.status,
                "elapsed_sec": result.elapsed_sec,
                "peak_rss_kb": result.peak_rss_kb if result.peak_rss_kb is not None else "",
                "factors": "*".join(result.factors) if result.factors else "",
                "error": result.error or "",
            }
        )
    return buffer.getvalue()


_COLOR_CODES = {STATUS_OK: "32", STATUS_TIMEOUT: "33", STATUS_FAILED: "31", STATUS_ERROR: "31"}


def _color_enabled(mode: str) -> bool:
    if mode == "never":
        return False
    if mode == "always":
        return True
    return bool(getattr(sys.stdout, "isatty", lambda: False)()) and not os.environ.get("NO_COLOR")


def _format_progress_status(status: str, mode: str) -> str:
    padded = f"{status:7s}"
    if not _color_enabled(mode):
        return padded
    code = _COLOR_CODES.get(status)
    return f"\033[{code}m{padded}\033[0m" if code else padded


@contextmanager
def _report_writer(directory: Path, interactive: bool) -> Iterator[Callable[[str, bytes], None]]:
    directory.mkdir(parents=True, exist_ok=True)
    streams: dict[str, io.BufferedWriter] = {}

    def write(name: str, data: bytes) -> None:
        path = directory / name
        if not interactive or os.name != "posix":
            path.write_bytes(data)
            return

        # A report can be removed or replaced while waiting for Enter.
        stream = streams.get(name)
        previous_size = 0
        if stream is not None:
            try:
                current = path.stat()
                unchanged = os.path.samestat(current, os.fstat(stream.fileno()))
            except FileNotFoundError:
                unchanged = False
            if unchanged:
                previous_size = current.st_size
                stream.seek(0)
            else:
                stream.close()
                stream = None
        if stream is None:
            stream = streams[name] = path.open("wb")
        stream.write(data)
        stream.flush()
        if len(data) < previous_size:
            stream.truncate()

    try:
        yield write
    finally:
        for stream in streams.values():
            stream.close()
