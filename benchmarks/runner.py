from __future__ import annotations

import argparse
import atexit
import csv
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
import io
import itertools
import json
import math
import re
import os
from pathlib import Path
import platform
import queue
import signal
import subprocess
import sys
import threading
import time
import traceback
from typing import TYPE_CHECKING

try:
    import resource
except ImportError:  # pragma: no cover - Windows has no resource module
    resource = None

if TYPE_CHECKING:
    import multiprocessing as mp
    from collections.abc import Callable, Iterator, Sequence

from algorithms import ALGORITHMS, IMPORT_TIME_SEC, get_algorithms
from algorithms.base import verify_factors
from algorithms.cpp_factorizers import native_status, preload_native_library
from benchmarks.dataset import BenchmarkCase, generate_suite


@dataclass
class CaseResult:
    algorithm: str
    category: str
    profile: str
    bits: int
    sample_index: int
    n: str
    status: str  # "ok", "timeout", "failed", "error"
    elapsed_sec: float
    factors: list[str] | None = None
    error: str | None = None
    run_index: int = 1
    peak_rss_kb: int | None = None


_Outcome = tuple[str, float, list[str] | None, str | None, int | None]

RUNNER_VERSION = "1.2.0"
JSON_SCHEMA_VERSION = 1
TABLE_DECIMALS = 2
_TASK_IDS = itertools.count(1)
PRESETS: dict[str, tuple[int, ...]] = {
    "quick": (32, 40, 48, 56),
    "standard": (32, 40, 48, 56, 64, 72),
    "extreme": (48, 56, 64, 72, 80, 88, 96),
}
CLI_EXAMPLES = """\
examples:
  python3 -m benchmarks.runner --preset quick --timeout 12 --samples 3 --output-dir results
  python3 -m benchmarks.runner --bits "32,40,48" --algorithms fermat,pollard_rho --jobs 2
  python3 -m benchmarks.runner --bits-file bits.txt --warmup --csv --compact-json
  python3 -m benchmarks.runner --bits 32 --algorithms fermat --no-isolation
  python3 -m benchmarks.runner --compare results/latest.json
  python3 -m benchmarks.runner --leaderboard-sort max_bits --memory-limit-mb 512
"""


@lru_cache(maxsize=16)
def _decimal(value: int) -> str:
    # Only reuse the decimal spelling of individual numbers in repeated reports.
    return str(value)


def _peak_rss_kb() -> int | None:
    if resource is None:
        return None
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports bytes, Linux reports kilobytes.
    return int(value // 1024) if sys.platform == "darwin" else int(value)


def _cpu_info() -> dict[str, object]:
    model = (platform.processor() or "").strip() or platform.machine() or "unknown"
    physical: int | None = None
    if sys.platform == "darwin":
        for key, target in (("machdep.cpu.brand_string", "model"), ("hw.physicalcpu", "physical")):
            try:
                out = subprocess.run(
                    ["sysctl", "-n", key], capture_output=True, text=True, timeout=1, check=False
                )
                value = out.stdout.strip()
                if out.returncode == 0 and value:
                    if target == "model":
                        model = value
                    else:
                        physical = int(value)
            except (OSError, subprocess.SubprocessError, ValueError):
                pass
    elif sys.platform.startswith("linux"):
        try:
            cores: set[tuple[str, str]] = set()
            physical_id = core_id = ""
            for line in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.lower().startswith("model name") and model == platform.machine():
                    model = line.split(":", 1)[1].strip()
                elif line.lower().startswith("physical id"):
                    physical_id = line.split(":", 1)[1].strip()
                elif line.lower().startswith("core id"):
                    core_id = line.split(":", 1)[1].strip()
                elif not line.strip() and core_id:
                    cores.add((physical_id, core_id))
                    core_id = ""
            physical = len(cores) or None
        except OSError:
            pass
    logical = os.cpu_count() or 1
    return {"cpu_model": model, "cpu_count_logical": logical, "cpu_count_physical": physical}


def _measure(algo_name: str, n: int) -> _Outcome:
    algo = ALGORITHMS[algo_name]
    t0 = time.perf_counter()
    res = algo.factor(n)
    elapsed = time.perf_counter() - t0
    peak = _peak_rss_kb()
    if res is None or not verify_factors(n, res):
        return "failed", elapsed, None, f"Invalid result: {res}", peak
    return "ok", elapsed, [_decimal(p) for p in sorted(res)], None, peak


def _next_task_id() -> int:
    return next(_TASK_IDS)


class _WorkerStop(Exception):
    pass


def _worker_sigterm(signum, frame):  # noqa: ARG001
    raise _WorkerStop


def _apply_worker_limits(memory_limit_mb: int | None, cpu_limit_sec: int | None) -> None:
    if resource is None:
        return
    if memory_limit_mb:
        limit = memory_limit_mb * 1024 * 1024
        with suppress(ValueError, OSError):
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    if cpu_limit_sec:
        with suppress(ValueError, OSError):
            resource.setrlimit(resource.RLIMIT_CPU, (cpu_limit_sec, cpu_limit_sec))


def _worker_loop(
    tasks: mp.Queue, results: mp.Queue,
    memory_limit_mb: int | None = None, cpu_limit_sec: int | None = None,
) -> None:
    # One long-lived process handles all cases, so Python is not restarted per case.
    if hasattr(signal, "SIGTERM") and threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, _worker_sigterm)
        if hasattr(signal, "SIGINT"):
            # The parent handles Ctrl+C and stops the worker with the sentinel.
            signal.signal(signal.SIGINT, signal.SIG_IGN)
    _apply_worker_limits(memory_limit_mb, cpu_limit_sec)
    # Preload every algorithm before the ready handshake so the first case is cold-free.
    for algo in get_algorithms("all"):
        _ = algo.name
    preload_native_library()
    results.put(("ready",))
    try:
        while True:
            task = tasks.get()
            if task is None:
                return
            task_id, algo_name, n = task
            try:
                outcome = _measure(algo_name, n)
            except Exception as exc:
                results.put((task_id, "error", 0.0, None, _format_worker_error(exc), None))
                continue
            results.put((task_id, *outcome))
    except _WorkerStop:
        return


def _demo_expired(signum, frame):
    raise TimeoutError


@contextmanager
def _demo_timer(enabled: bool):
    # Install the handler once per series, but arm it separately for each input.
    if not (
        enabled and hasattr(signal, "setitimer")
        and threading.current_thread() is threading.main_thread()
        and signal.getsignal(signal.SIGALRM) == signal.SIG_DFL
        and signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
    ):
        yield False
        return

    previous = signal.signal(signal.SIGALRM, _demo_expired)
    try:
        yield True
    finally:
        signal.signal(signal.SIGALRM, previous)


def _run_demo_fixture(n: int, timeout: float) -> _Outcome:
    try:
        signal.setitimer(signal.ITIMER_REAL, timeout)
        return _measure("fermat", n)
    except TimeoutError:
        return "timeout", timeout, None, None, _peak_rss_kb()
    except Exception as exc:
        return "error", 0.0, None, _format_worker_error(exc), None
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def _get_mp_context() -> mp.context.BaseContext:
    import multiprocessing as mp

    # 'fork' on Linux and macOS avoids Python interpreter startup for the worker.
    # 'spawn' re-imports the main script in the child process. runner.py keeps its
    # `if __name__ == "__main__": main()` guard, so the import does not start a
    # second CLI run. Custom launchers that call main() need the same guard.
    if "fork" in mp.get_all_start_methods():
        return mp.get_context("fork")
    return mp.get_context("spawn")


_WORKER_START_SECONDS: list[float] = []
_WORKER_MEMORY_LIMIT_MB: int | None = None
_WORKER_CPU_LIMIT_SEC: int | None = None
_NO_ISOLATION = False
_WORKER_TRACEBACK = False


def _format_worker_error(exc: Exception) -> str:
    if _WORKER_TRACEBACK:
        return "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    return f"{type(exc).__name__}: {exc}"


class _WorkerProcess:
    """Reusable isolated process. A timeout or crash replaces it.

    Queue decision (measured 2026-12-21, Python 3.13.13, arm macOS, fork context,
    2000 request/reply pairs in one child process):
      multiprocessing.Queue:       42.0 us/message (~23,800 msg/s)
      multiprocessing.SimpleQueue: 23.0 us/message (~43,400 msg/s)
    SimpleQueue is about 1.8x faster, but it only offers get(), put(), empty()
    and close(). The worker protocol needs timeout polling, draining late replies
    with get_nowait() and cancel_join_thread() on shutdown. Queue stays the
    default because one message is tiny compared with each factorization case.
    """

    def __init__(self) -> None:
        ctx = _get_mp_context()
        self._tasks: mp.Queue = ctx.Queue()
        self._results: mp.Queue = ctx.Queue()
        self._proc = ctx.Process(
            target=_worker_loop,
            args=(
                self._tasks, self._results,
                _WORKER_MEMORY_LIMIT_MB, _WORKER_CPU_LIMIT_SEC,
            ),
            daemon=True,
        )
        started = time.perf_counter()
        self._proc.start()
        self.ready = False
        ready_deadline = time.monotonic() + 5.0
        while time.monotonic() < ready_deadline:
            try:
                message = self._results.get(timeout=0.05)
            except queue.Empty:
                if not self._proc.is_alive():
                    break
                continue
            if message == ("ready",):
                self.ready = True
                break
        self.startup_sec = time.perf_counter() - started
        _WORKER_START_SECONDS.append(self.startup_sec)

    def is_alive(self) -> bool:
        return self._proc.is_alive()

    def run(self, algo_name: str, n: int, timeout: float) -> _Outcome:
        if not self._proc.is_alive():
            return "error", 0.0, None, "Worker exited without returning a result", None

        task_id = _next_task_id()
        self._tasks.put((task_id, algo_name, n))
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return "timeout", timeout, None, None, None
            try:
                reply = self._results.get(timeout=min(remaining, 0.05))
            except queue.Empty:
                if not self._proc.is_alive():
                    return "error", 0.0, None, "Worker exited without returning a result", None
                continue
            # Drop late replies from earlier tasks so they never answer a new case.
            if not isinstance(reply, tuple) or len(reply) != 6 or reply[0] != task_id:
                continue
            _, status, elapsed, factors, err, peak_rss_kb = reply
            return status, elapsed, factors, err, peak_rss_kb

    def _close_queues(self) -> None:
        # Discard any late replies before closing the queues.
        while True:
            try:
                self._results.get_nowait()
            except queue.Empty:
                break
        for q in (self._tasks, self._results):
            q.cancel_join_thread()
            q.close()

    def stop(self) -> None:
        proc = self._proc
        if not proc.is_alive():
            # Fast path: no sentinel, no terminate and no extra join wait.
            proc.join(timeout=0)
            self._close_queues()
            return
        with suppress(BrokenPipeError, OSError, ValueError):
            self._tasks.put(None)
        proc.join(timeout=0.5)
        if proc.is_alive():
            proc.terminate()
            proc.join(timeout=1.0)
        if proc.is_alive():
            proc.kill()
            proc.join()
        self._close_queues()


_WORKER: _WorkerProcess | None = None
_WORKER_LOCK = threading.Lock()
_WORKER_RESTARTS = 0
_WORKER_RESTART_REASONS: dict[str, int] = {"timeout": 0, "crash": 0}


def _shutdown_worker() -> None:
    global _WORKER
    with _WORKER_LOCK:
        if _WORKER is not None:
            _WORKER.stop()
            _WORKER = None


atexit.register(_shutdown_worker)


def _run_isolated(algo_name: str, n: int, timeout: float) -> _Outcome:
    global _WORKER, _WORKER_RESTARTS
    if _NO_ISOLATION:
        try:
            return _measure(algo_name, n)
        except Exception as exc:
            return "error", 0.0, None, _format_worker_error(exc), None
    with _WORKER_LOCK:
        if _WORKER is None:
            _WORKER = _WorkerProcess()
        outcome = _WORKER.run(algo_name, n, timeout)
        if outcome[0] == "timeout" or not _WORKER.is_alive():
            reason = "timeout" if outcome[0] == "timeout" else "crash"
            _WORKER.stop()
            _WORKER = None
            _WORKER_RESTARTS += 1
            _WORKER_RESTART_REASONS[reason] += 1
        return outcome


class _WorkerPool:
    """Fixed set of isolated workers for parallel case execution."""

    def __init__(self, jobs: int) -> None:
        self._jobs = jobs
        self._free: queue.Queue[_WorkerProcess] = queue.Queue()
        self._workers = [_WorkerProcess() for _ in range(jobs)]
        for worker in self._workers:
            self._free.put(worker)

    def run_many(self, tasks: list[tuple[str, int, float]]) -> list[_Outcome]:
        global _WORKER_RESTARTS
        outcomes: list[_Outcome | None] = [None] * len(tasks)

        def execute(index: int, algo_name: str, n: int, timeout: float) -> None:
            global _WORKER_RESTARTS
            worker = self._free.get()
            try:
                outcome = worker.run(algo_name, n, timeout)
                if outcome[0] == "timeout" or not worker.is_alive():
                    reason = "timeout" if outcome[0] == "timeout" else "crash"
                    old = worker
                    worker.stop()
                    worker = _WorkerProcess()
                    self._workers[self._workers.index(old)] = worker
                    with _WORKER_LOCK:
                        _WORKER_RESTARTS += 1
                        _WORKER_RESTART_REASONS[reason] += 1
            finally:
                self._free.put(worker)
            outcomes[index] = outcome

        with ThreadPoolExecutor(max_workers=self._jobs) as executor:
            futures = [executor.submit(execute, i, *task) for i, task in enumerate(tasks)]
            for future in futures:
                future.result()
        return [
            item if item is not None else ("error", 0.0, None, "Missing parallel result", None)
            for item in outcomes
        ]

    def stop(self) -> None:
        while not self._free.empty():
            self._free.get_nowait().stop()


def run_single_case(
    algo_name: str, category: str, case: BenchmarkCase, timeout: float, *, demo_fixture: bool = False
) -> CaseResult:
    if (
        demo_fixture and not _NO_ISOLATION and algo_name == "fermat"
        and timeout > 0 and threading.current_thread() is threading.main_thread()
    ):
        if hasattr(signal, "SIGALRM") and signal.getsignal(signal.SIGALRM) is _demo_expired:
            outcome = _run_demo_fixture(case.n, timeout)
        else:
            # Standalone callers do not have a series-wide handler.
            with _demo_timer(True) as available:
                outcome = (
                    _run_demo_fixture(case.n, timeout) if available
                    else _run_isolated(algo_name, case.n, timeout)
                )
    else:
        outcome = _run_isolated(algo_name, case.n, timeout)
    status, elapsed, factors, err, peak_rss_kb = outcome
    return CaseResult(
        algorithm=algo_name,
        category=category,
        profile=case.profile,
        bits=case.bits,
        sample_index=case.sample_index,
        n=_decimal(case.n),
        status=status,
        elapsed_sec=elapsed,
        factors=factors,
        error=err,
        peak_rss_kb=peak_rss_kb,
    )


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
        times = [r.elapsed_sec for r in results if r.algorithm == algo and r.status == "ok"]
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


def _shorten_n(value: str, head: int = 8, tail: int = 8) -> str:
    if len(value) <= head + tail:
        return value
    return f"{value[:head]}...{value[-tail:]}"


def _shorten_error(message: str) -> str:
    return re.sub(r"\d{17,}", lambda match: _shorten_n(match.group(0)), message)


def _format_table_duration(seconds: float) -> str:
    return f"{seconds:.{TABLE_DECIMALS}f} s"


def _format_table_estimate(log2_sec: float) -> str:
    if log2_sec < 40:
        return f"{2.0 ** log2_sec:.{TABLE_DECIMALS}f} s"
    log10_years = (log2_sec * math.log10(2.0)) - math.log10(31_557_600.0)
    suffix = " (🌌)" if log10_years >= 12 else ""
    return f"~10^{log10_years:.{TABLE_DECIMALS}f} yr{suffix}"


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
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom
    intercept = my - slope * mx
    return slope, intercept


def _format_extrapolated_log2(log2_sec: float) -> str:
    if log2_sec < 40:
        return _format_duration(2.0 ** log2_sec)
    log10_years = (log2_sec * math.log10(2.0)) - math.log10(31_557_600.0)
    if log10_years < 12:
        return f"~10^{log10_years:.1f} yr"
    return f"~10^{log10_years:.1f} yr (🌌)"


def load_cases_from_csv(path: Path) -> list[BenchmarkCase]:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ValueError(f"could not read file: {exc}") from exc
    rows = [
        (idx, row) for idx, row in enumerate(csv.reader(io.StringIO(text)), start=1)
        if any(cell.strip() for cell in row)
    ]
    if not rows:
        raise ValueError("file is empty")
    n_col = 0
    header = False
    _, first_row = rows[0]
    try:
        int(first_row[0].strip(), 10)
    except (ValueError, IndexError):
        header = True
        lowered = [cell.strip().lower() for cell in first_row]
        if "n" not in lowered:
            raise ValueError("header must contain an 'n' column")
        n_col = lowered.index("n")
    data_rows = rows[1:] if header else rows
    if not data_rows:
        raise ValueError("no test numbers found")
    cases: list[BenchmarkCase] = []
    seen: dict[int, int] = {}
    for row_idx, row in data_rows:
        if n_col >= len(row):
            raise ValueError(f"row {row_idx}: missing n value")
        raw = row[n_col].strip()
        if not raw.isdigit():
            raise ValueError(f"row {row_idx}: n must be a positive decimal integer, got {raw!r}")
        n = int(raw)
        if n < 4:
            raise ValueError(f"row {row_idx}: n must be >= 4, got {n}")
        if n in seen:
            raise ValueError(f"row {row_idx}: duplicate n (first at row {seen[n]})")
        seen[n] = row_idx
        cases.append(BenchmarkCase(n.bit_length(), "csv", len(cases) + 1, n))
    return cases


def _compare_results(current: list[CaseResult], previous: list[dict]) -> list[dict]:
    def medians(entries: list[dict]) -> dict[tuple[str, str, int], float]:
        buckets: dict[tuple[str, str, int], list[float]] = {}
        for entry in entries:
            if entry.get("status") != "ok":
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
        rows.append({
            "algorithm": key[0],
            "profile": key[1],
            "bits": key[2],
            "previous_sec": round(prev, 6) if prev is not None else None,
            "current_sec": round(cur, 6) if cur is not None else None,
            "delta_sec": round(cur - prev, 6) if cur is not None and prev is not None else None,
            "factor": round(cur / prev, 6) if cur is not None and prev is not None and prev > 0 else None,
        })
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
    "scaling": ("## 🔮 Scaling & RSA-2048 Extrapolation (`{profile}`)", "## 🔮 Scaling & RSA-2048 Extrapolation (`{profile}`)"),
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
) -> str:
    """Build the Markdown summary with status counts, leaderboard, tables and curve."""
    text = _report_text(lang)
    status_counts = {status: 0 for status in ("ok", "timeout", "failed", "error")}
    for result in results:
        status_counts[result.status] = status_counts.get(result.status, 0) + 1

    lines: list[str] = [
        "# 🔐 RSAKnacker — Benchmark & Research Report",
        "",
        f"- **Timestamp (UTC):** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"- **Hardware:** Python {platform.python_version()} | `{platform.processor() or platform.machine()}` | **{os.cpu_count()} CPU Cores**",
        f"- **Config:** {f'Preset=`{preset}` | ' if preset else ''}"
        f"{f'Parallel=`{jobs} workers` (timings may be distorted) | ' if parallel else ''}"
        f"Bits=`{','.join(map(str, bit_sizes))}` | Samples/Bit=`{samples}` | Timeout=`{timeout}s`",
        f"- **Runner:** {RUNNER_VERSION} | **Status:** {status_counts['ok']} ok, {status_counts['timeout']} timeout, "
        f"{status_counts['failed']} failed, {status_counts['error']} error",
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
                subset = [r for r in results if r.profile == prof and r.bits == bits and r.algorithm == algo]
                if subset and all(r.status == "ok" for r in subset):
                    avg_map[(prof, algo, bits)] = _median([r.elapsed_sec for r in subset])

    failed_cases = [r for r in results if r.status in ("failed", "error")]
    if failed_cases:
        lines.append(text["failed_cases"])
        lines.append("")
        lines.append(f"| Algorithm | {text['profile']} | Bits | Sample | N | Status | Error |")
        lines.append("|---|---|---|---|---|---|---|")
        for r in failed_cases:
            err = _shorten_error(r.error or "").replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| `{r.algorithm}` | `{r.profile}` | {r.bits}-bit | #{r.sample_index} "
                f"| `{_shorten_n(r.n)}` | `{r.status}` | {err} |"
            )
        lines.append("")

    lines.append(text["leaderboard"])
    lines.append("")
    lines.append(
        "| Rank | Algorithm | Type | Max Bits Factored (test data) | Wins | Timeouts "
        "| Avg Speedup vs `pollard_rho` |"
    )
    lines.append("|---|---|---|---|---|---|---|")

    algo_stats = []
    for algo in algo_names:
        cat = ALGORITHMS[algo].category
        solved_bits = [b for (p, a, b) in avg_map if a == algo]
        max_bits = max(solved_bits) if solved_bits else 0
        timeouts_count = sum(1 for r in results if r.algorithm == algo and r.status == "timeout")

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
    for rank, (max_bits, wins, speedup, algo, cat, timeouts_count) in enumerate(algo_stats, start=1):
        badge = "🧪 IDEA" if cat == "idea" else "📏 BASE"
        sp_str = f"**{speedup:.{TABLE_DECIMALS}f}×**" if speedup > 0 else "—"
        mb_str = f"**{max_bits}-bit**" if max_bits > 0 else "—"
        lines.append(
            f"| #{rank} | `{algo}` | {badge} | {mb_str} | {wins} | {timeouts_count} | {sp_str} |"
        )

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

    timeout_counts = {
        algo: sum(1 for r in results if r.algorithm == algo and r.status == "timeout")
        for algo in algo_names
    }
    if any(timeout_counts.values()):
        labels = ", ".join(f'"{algo}"' for algo in algo_names)
        bars = ", ".join(str(timeout_counts[algo]) for algo in algo_names)
        lines.extend([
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
        ])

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
                subset = [r for r in results if r.profile == prof and r.bits == bits and r.algorithm == algo]
                ok_runs = [r for r in subset if r.status == "ok"]
                timeouts = [r for r in subset if r.status == "timeout"]
                failed_runs = [r for r in subset if r.status in ("failed", "error")]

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
                    row_cells.append(
                        f"⚠️ {_format_table_duration(median_t)} ({', '.join(counts)})"
                    )
                elif timeouts:
                    extra = f", {len(failed_runs)} failed/error" if failed_runs else ""
                    row_cells.append(
                        f"⏱️ >{timeout:.{TABLE_DECIMALS}f}s ({len(timeouts)} timeout{extra})"
                    )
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
        return "\n".join(lines).rstrip() + "\n"

    lines.append(text["scaling"].format(profile=primary_prof))
    lines.append("")
    lines.append(text["extrapolation_note"])
    lines.append("")
    lines.append("| Algorithm | Growth / +8 Bits | Est. RSA-128 | Est. RSA-256 | Est. RSA-512 | Est. RSA-1024 | Est. RSA-2048 |")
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
        lines.append(
            f"| `{algo}` | **{growth_8:.{TABLE_DECIMALS}f}×** | " + " | ".join(ests) + " |"
        )

    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


@lru_cache(maxsize=1)
def _interactive_encoder():
    # Keep optional JSON support out of the startup path for isolated workers.
    try:
        import orjson
    except ImportError:
        return lambda payload: json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return orjson.dumps


def build_csv(results: list[CaseResult]) -> str:
    buffer = io.StringIO()
    fields = [
        "algorithm", "category", "profile", "bits", "sample_index", "run_index",
        "n", "status", "elapsed_sec", "peak_rss_kb", "factors", "error",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for result in results:
        writer.writerow({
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
        })
    return buffer.getvalue()


_COLOR_CODES = {"ok": "32", "timeout": "33", "failed": "31", "error": "31"}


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
    streams = {}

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


def main() -> None:
    global _WORKER_RESTARTS, _WORKER_MEMORY_LIMIT_MB, _WORKER_CPU_LIMIT_SEC, _NO_ISOLATION
    global _WORKER_TRACEBACK
    parser = argparse.ArgumentParser(
        description="Run RSA factorization benchmarks.",
        epilog=CLI_EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--demo-2048", action="store_true",
        help="Use synthetic 2048-bit close-prime examples with Fermat. Overrides bits, profile and algorithms.",
    )
    parser.add_argument("--bits", default="32,40,48,56,64", help="Comma-separated RSA bit sizes")
    parser.add_argument(
        "--bits-file", default=None,
        help="Read bit sizes from a file (comma, space or newline separated; # comments skipped).",
    )
    parser.add_argument(
        "--input-csv", default=None, metavar="PATH",
        help="Read test numbers from a CSV file (first column or an 'n' header column).",
    )
    parser.add_argument(
        "--dataset-cache", default=None, metavar="DIR",
        help="Cache generated test suites as JSON in DIR and reuse them for equal parameters.",
    )
    parser.add_argument(
        "--warmup", action="store_true",
        help="Run one untimed warmup case per algorithm before the measured cases.",
    )
    parser.add_argument(
        "--leaderboard-sort", choices=["wins", "max_bits"], default="wins",
        help="Leaderboard order: wins (default) or max_bits.",
    )
    parser.add_argument(
        "--lang", choices=["de", "en"], default="de",
        help="Language of the Markdown report: de (default) or en.",
    )
    parser.add_argument(
        "--color", choices=["auto", "always", "never"], default="auto",
        help="Color terminal progress output: auto (TTY only, default), always or never.",
    )
    parser.add_argument(
        "--compare", default=None, metavar="PATH",
        help="Compare results against an earlier latest.json and add a diff table.",
    )
    parser.add_argument(
        "--memory-limit-mb", type=int, default=None,
        help="Set a memory limit (RLIMIT_AS) in the worker process (POSIX only).",
    )
    parser.add_argument(
        "--cpu-limit-sec", type=int, default=None,
        help="Set a CPU time limit (RLIMIT_CPU) in the worker process (POSIX only).",
    )
    parser.add_argument(
        "--no-isolation", action="store_true",
        help="Run cases in the main process without worker isolation or timeout (debugging).",
    )
    parser.add_argument(
        "--worker-traceback", action="store_true",
        help="Store the full Python traceback in the JSON error text when a worker case fails.",
    )
    parser.add_argument(
        "--preset", choices=sorted(PRESETS), default=None,
        help="Named bit-size preset: quick, standard or extreme. Overrides --bits.",
    )
    parser.add_argument("--algorithms", default="all", help="Comma-separated algorithm names or 'all'")
    parser.add_argument(
        "--profile",
        default="balanced",
        choices=["balanced", "close_primes", "smooth", "unbalanced", "all"],
        help="RSA key generation profile",
    )
    parser.add_argument("--timeout", type=float, default=15.0, help="Per-case timeout in seconds")
    parser.add_argument("--samples", type=int, default=3, help="Number of RSA keys per bit size")
    parser.add_argument("--repeat", type=int, default=1, help="Run the same --demo-2048 samples this many times")
    parser.add_argument(
        "--interactive", action="store_true",
        help="Keep the demo open and press Enter to run another full series without restarting Python.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    parser.add_argument("--output-dir", default="results", help="Directory for JSON & Markdown output")
    parser.add_argument("--version", action="version", version=f"RSAKnacker {RUNNER_VERSION}")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Generate the test suite and print its cases without running measurements.",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress per-case lines and the report on stdout.")
    parser.add_argument("--csv", action="store_true", help="Also write results.csv with one row per case.")
    parser.add_argument(
        "--compact-json", action="store_true",
        help="Write latest.json without indentation to reduce its size.",
    )
    parser.add_argument(
        "--jobs", type=int, default=1,
        help="Worker processes running cases in parallel (default: 1). "
        "Values > 1 are marked as parallel in the report and distort single timings.",
    )
    parser.add_argument(
        "--list-algorithms", action="store_true",
        help="List all registered algorithms with category and description, then exit.",
    )
    args = parser.parse_args()

    if args.list_algorithms:
        for algo in get_algorithms("all"):
            print(f"{algo.name:22s} {algo.category:8s} {algo.description}")
        return
    _WORKER_RESTARTS = 0
    for key in _WORKER_RESTART_REASONS:
        _WORKER_RESTART_REASONS[key] = 0
    _WORKER_START_SECONDS.clear()
    _shutdown_worker()

    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    if args.samples < 1:
        parser.error("--samples must be positive")
    if args.repeat < 1:
        parser.error("--repeat must be positive")
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    if args.memory_limit_mb is not None and args.memory_limit_mb <= 0:
        parser.error("--memory-limit-mb must be positive")
    if args.cpu_limit_sec is not None and args.cpu_limit_sec <= 0:
        parser.error("--cpu-limit-sec must be positive")
    _WORKER_MEMORY_LIMIT_MB = args.memory_limit_mb
    _WORKER_CPU_LIMIT_SEC = args.cpu_limit_sec
    _NO_ISOLATION = args.no_isolation
    _WORKER_TRACEBACK = args.worker_traceback
    preload_native_library()
    if args.repeat != 1 and not args.demo_2048:
        parser.error("--repeat requires --demo-2048")
    if args.interactive and not args.demo_2048:
        parser.error("--interactive requires --demo-2048")
    compare_payload: dict | None = None
    if args.compare:
        try:
            compare_payload = json.loads(Path(args.compare).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            parser.error(f"--compare could not read JSON: {exc}")
        if not isinstance(compare_payload, dict) or not isinstance(compare_payload.get("results"), list):
            parser.error("--compare needs a latest.json with a results list")
    if args.input_csv and args.demo_2048:
        parser.error("--input-csv cannot be combined with --demo-2048")
    if args.demo_2048:
        args.bits, args.profile, args.algorithms = "2048", "close_primes", "fermat"
        args.preset = None
    elif args.bits_file:
        try:
            content = Path(args.bits_file).read_text(encoding="utf-8")
        except OSError as exc:
            parser.error(f"--bits-file could not be read: {exc}")
        tokens: list[str] = []
        for line in content.splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                tokens.extend(re.split(r"[,\s]+", line))
        args.bits = ",".join(tokens)
    elif args.preset:
        args.bits = ",".join(str(size) for size in PRESETS[args.preset])

    try:
        bit_sizes = [int(b.strip()) for b in args.bits.split(",") if b.strip()]
    except ValueError:
        parser.error(f"--bits must be a comma-separated list of integers, got {args.bits!r}")
    if not bit_sizes:
        parser.error("--bits must list at least one bit size")
    if any(b < 16 for b in bit_sizes):
        parser.error("--bits must all be >= 16")
    bit_sizes = sorted(set(bit_sizes))
    raw_algos = [a.strip() for a in args.algorithms.split(",") if a.strip()]
    if raw_algos and args.algorithms.strip().lower() != "all":
        duplicates = sorted({name for name in raw_algos if raw_algos.count(name) > 1})
        if duplicates:
            parser.error(f"--algorithms has duplicate names: {', '.join(duplicates)}")
    algo_names = [a.name for a in get_algorithms(args.algorithms)]
    profiles = ["balanced", "close_primes", "smooth", "unbalanced"] if args.profile == "all" else [args.profile]
    prep_start = time.perf_counter()
    use_fixtures = args.demo_2048 and args.seed == 42 and 1 <= args.samples <= 3
    if args.input_csv:
        try:
            cases = load_cases_from_csv(Path(args.input_csv))
        except ValueError as exc:
            parser.error(f"--input-csv: {exc}")
        bit_sizes = sorted({case.bits for case in cases})
        profiles = ["csv"]
        args.profile = "csv"
        args.preset = None
    elif use_fixtures:
        # The default suite's public inputs only. The worker must still find both factors.
        inputs = Path(__file__).with_name("demo_2048.txt").read_text(encoding="ascii").splitlines()
        cases = [BenchmarkCase(2048, "close_primes", i, int(n)) for i, n in enumerate(inputs[:args.samples], 1)]
        if len(cases) != args.samples or any(c.n.bit_length() != 2048 for c in cases):
            raise ValueError("Invalid 2048-bit demo inputs")
    else:
        def show_generation_progress(done: int, total: int) -> None:
            print(f"Erzeuge Fall {done} von {total}", flush=True)

        cases = generate_suite(
            bit_sizes=bit_sizes, samples=args.samples, profile=args.profile, seed=args.seed,
            cache_dir=args.dataset_cache,
            progress=None if args.quiet or args.dry_run else show_generation_progress,
        )
    prep_seconds = time.perf_counter() - prep_start

    if args.dry_run:
        for case in cases:
            print(f"[{case.profile} | {case.bits:3d}-bit | #{case.sample_index}] n={case.n}")
        print(
            f"Dry run: {len(cases)} cases, {len(algo_names)} algorithms, "
            f"timeout {args.timeout:g}s, preparation {_format_duration(prep_seconds)}"
        )
        return

    wrote_step_summary = False
    with _report_writer(Path(args.output_dir), args.interactive) as write_report:
        while True:
            start = time.perf_counter()
            try:
                with _demo_timer(use_fixtures and args.timeout > 0) as timed:
                    results = _run_cases(args, bit_sizes, algo_names, profiles, cases, timed)
            except KeyboardInterrupt:
                _shutdown_worker()
                print("\nAbgebrochen.", file=sys.stderr, flush=True)
                return
            md_report = _write_results(
                args, bit_sizes, algo_names, profiles, results, use_fixtures, prep_seconds, write_report,
                compare_payload,
            )
            if not wrote_step_summary:
                step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
                if step_summary:
                    with open(step_summary, "a", encoding="utf-8") as fh:
                        fh.write(md_report + "\n")
                wrote_step_summary = True
            if not args.interactive:
                return
            duration = _format_duration(time.perf_counter() - start)
            print(f"Testserie inklusive Berichten in {duration} abgeschlossen. Enter wiederholt, q beendet.", flush=True)
            try:
                if input().strip():
                    return
            except (EOFError, KeyboardInterrupt):
                _shutdown_worker()
                return


def _run_warmup(
    args: argparse.Namespace, algo_names: list[str], cases: Sequence[BenchmarkCase], timed: bool
) -> None:
    if not args.warmup or not cases:
        return
    warmup_case = cases[0]
    for name in algo_names:
        run_single_case(name, ALGORITHMS[name].category, warmup_case, timeout=args.timeout, demo_fixture=timed)


def _run_cases(
    args: argparse.Namespace, bit_sizes: list[int], algo_names: list[str], profiles: list[str],
    cases: Sequence[BenchmarkCase], timed: bool,
) -> list[CaseResult]:
    _run_warmup(args, algo_names, cases, timed)
    if args.jobs > 1 and not args.demo_2048 and not args.no_isolation:
        return _run_cases_parallel(args, bit_sizes, algo_names, profiles, cases)
    results: list[CaseResult] = []
    timed_out_bit: dict[tuple[str, str], int] = {}
    total_cases = len(cases) * len(algo_names) * args.repeat
    progress = 0

    for prof in profiles:
        for bits in bit_sizes:
            bit_cases = [c for c in cases if c.profile == prof and c.bits == bits]
            for name in algo_names:
                algo = ALGORITHMS[name]
                if (algo.name, prof) in timed_out_bit and bits > timed_out_bit[(algo.name, prof)]:
                    for case in bit_cases:
                        progress += 1
                        results.append(
                            CaseResult(
                                algorithm=algo.name,
                                category=algo.category,
                                profile=case.profile,
                                bits=case.bits,
                                sample_index=case.sample_index,
                                n=str(case.n),
                                status="timeout",
                                elapsed_sec=args.timeout,
                            )
                        )
                    continue

                algo_bit_results: list[CaseResult] = []
                for run_index in range(1, args.repeat + 1):
                    label = f"Run {run_index}/{args.repeat} | " if args.repeat > 1 else ""
                    for case in bit_cases:
                        progress += 1
                        res = run_single_case(
                            algo.name, algo.category, case, timeout=args.timeout, demo_fixture=timed
                        )
                        res.run_index = run_index
                        if not args.quiet and (not args.interactive or res.status != "ok"):
                            print(
                                f"Fall {progress} von {total_cases} | "
                                f"[{label}{prof} | {bits:3d}-bit | #{case.sample_index}] "
                                f"{algo.name:22s} -> {_format_progress_status(res.status, args.color)} ({_format_duration(res.elapsed_sec)})",
                                flush=True,
                            )
                        results.append(res)
                        algo_bit_results.append(res)

                if algo_bit_results and all(r.status == "timeout" for r in algo_bit_results):
                    timed_out_bit[(algo.name, prof)] = bits

    return results


def _run_cases_parallel(
    args: argparse.Namespace, bit_sizes: list[int], algo_names: list[str], profiles: list[str],
    cases: Sequence[BenchmarkCase],
) -> list[CaseResult]:
    entries: list[tuple[str, int, str, int, BenchmarkCase]] = []
    for prof in profiles:
        for bits in bit_sizes:
            bit_cases = [c for c in cases if c.profile == prof and c.bits == bits]
            for name in algo_names:
                for run_index in range(1, args.repeat + 1):
                    for case in bit_cases:
                        entries.append((prof, bits, name, run_index, case))

    pool = _WorkerPool(args.jobs)
    try:
        outcomes = pool.run_many([(name, case.n, args.timeout) for _, _, name, _, case in entries])
    finally:
        pool.stop()

    results: list[CaseResult] = []
    total_cases = len(entries)
    for progress, ((prof, bits, name, run_index, case), (status, elapsed, factors, err, peak_rss_kb)) in enumerate(
        zip(entries, outcomes), start=1
    ):
        res = CaseResult(
            algorithm=name,
            category=ALGORITHMS[name].category,
            profile=prof,
            bits=bits,
            sample_index=case.sample_index,
            n=_decimal(case.n),
            status=status,
            elapsed_sec=elapsed,
            factors=factors,
            error=err,
            run_index=run_index,
            peak_rss_kb=peak_rss_kb,
        )
        if not args.quiet and not args.interactive:
            print(
                f"Fall {progress} von {total_cases} | "
                f"[parallel {prof} | {bits:3d}-bit | #{case.sample_index}] "
                f"{name:22s} -> {_format_progress_status(res.status, args.color)} ({_format_duration(elapsed)})",
                flush=True,
            )
        results.append(res)
    return results


def _write_results(
    args: argparse.Namespace, bit_sizes: list[int], algo_names: list[str], profiles: list[str],
    results: list[CaseResult], use_fixtures: bool, prep_seconds: float, write_report: Callable[[str, bytes], None],
    compare_payload: dict[str, object] | None = None,
) -> str:
    parallel = args.jobs > 1 and not args.demo_2048
    comparison = (
        _compare_results(results, compare_payload["results"])  # type: ignore[arg-type]
        if compare_payload is not None else None
    )
    # latest.json schema (JSON_SCHEMA_VERSION = 1):
    #   schema_version   int    schema revision for this payload layout.
    #   timestamp_utc    str    ISO-8601 UTC time when the run finished.
    #   preparation_sec  float  seconds spent generating or loading the test cases.
    #   config           object CLI inputs: input_source, dataset_cache, bits,
    #                          algorithms, preset, parallel, jobs, profile, timeout,
    #                          samples, repeat, seed, warmup, leaderboard_sort, lang,
    #                          color, memory/cpu limits, isolation and traceback flags.
    #   environment      object Runner, Python, CPU, worker and native-library data.
    #   results          list   one object per measured case: algorithm, category,
    #                          profile, bits, sample_index, run_index, n, status,
    #                          elapsed_sec, factors, error, peak_rss_kb.
    #   statistics       object per algorithm: ok_count, median_sec, p50_sec, p95_sec.
    #   comparison       list   optional diff rows when --compare is used.
    json_payload: dict[str, object] = {
        "schema_version": JSON_SCHEMA_VERSION,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "preparation_sec": prep_seconds,
        "config": {
            "input_source": "fixtures" if use_fixtures else ("csv" if args.input_csv else "generated"),
            "dataset_cache": args.dataset_cache,
            "bits": bit_sizes,
            "algorithms": algo_names,
            "preset": args.preset,
            "parallel": parallel,
            "jobs": args.jobs,
            "profile": args.profile,
            "timeout": args.timeout,
            "samples": args.samples,
            "repeat": args.repeat,
            "seed": args.seed,
            "warmup": args.warmup,
            "leaderboard_sort": args.leaderboard_sort,
            "lang": args.lang,
            "color": args.color,
            "memory_limit_mb": args.memory_limit_mb,
            "cpu_limit_sec": args.cpu_limit_sec,
            "no_isolation": args.no_isolation,
            "worker_traceback": args.worker_traceback,
        },
        "environment": {
            "runner_version": RUNNER_VERSION,
            "worker_restarts": _WORKER_RESTARTS,
            "worker_restart_reasons": dict(_WORKER_RESTART_REASONS),
            "worker_start_sec": round(_WORKER_START_SECONDS[-1], 6) if _WORKER_START_SECONDS else None,
            "worker_start_sec_avg": round(sum(_WORKER_START_SECONDS) / len(_WORKER_START_SECONDS), 6)
            if _WORKER_START_SECONDS else None,
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "algorithm_import_sec": round(IMPORT_TIME_SEC, 6),
            "native_load_sec": native_status()["load_sec"],
            "native_library": native_status(),
            **_cpu_info(),
        },
        "results": [vars(r) for r in results],
        "statistics": _runtime_statistics(results),
    }
    if comparison is not None:
        json_payload["comparison"] = comparison
    if args.interactive:
        encoded = _interactive_encoder()(json_payload)
    elif args.compact_json:
        encoded = json.dumps(json_payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    else:
        encoded = json.dumps(json_payload, indent=2, ensure_ascii=False).encode("utf-8")
    write_report("latest.json", encoded)
    if args.csv:
        write_report("results.csv", build_csv(results).encode("utf-8"))

    md_report = build_markdown_report(
        results=results,
        bit_sizes=bit_sizes,
        algo_names=algo_names,
        profiles=profiles,
        timeout=args.timeout,
        samples=args.samples,
        preset=args.preset,
        jobs=args.jobs,
        parallel=parallel,
        leaderboard_sort=args.leaderboard_sort,
        comparison=comparison,
        lang=args.lang,
    )
    if args.demo_2048:
        report_text = _report_text(args.lang)
        source_key = "prep_source_fixtures" if use_fixtures else "prep_source_generated"
        source = report_text[source_key]
        if args.repeat > 1:
            passed = sum(r.status == "ok" for r in results)
            md_report += "\n" + report_text["runs"].format(
                repeat=args.repeat, samples=args.samples, passed=passed, total=len(results)
            ) + "\n"
        md_report += "\n" + report_text["prep_note"].format(
            source=source, duration=_format_duration(prep_seconds)
        ) + "\n"
    write_report("summary.md", md_report.encode("utf-8"))
    if not args.quiet:
        print("\n" + md_report)
    return md_report


if __name__ == "__main__":
    main()
