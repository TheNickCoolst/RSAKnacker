"""CLI and orchestration for RSA factorization benchmarks."""

from __future__ import annotations

import argparse
import atexit
import csv
import io
import json
import math
import os
import platform
import queue
import re
import signal
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from typing import TextIO

from algorithms import ALGORITHMS, IMPORT_TIME_SEC, get_algorithms
from algorithms.cpp_factorizers import native_status, preload_native_library
from benchmarks.dataset import PROFILES, BenchmarkCase, generate_suite
from benchmarks.log import configure_logging, get_logger
from benchmarks.reporting import _COLOR_CODES as _COLOR_CODES
from benchmarks.reporting import _REPORT_STRINGS as _REPORT_STRINGS
from benchmarks.reporting import (
    JSON_SCHEMA_VERSION,
    RUNNER_VERSION,
    CaseResult,
    _compare_results,
    _decimal,
    _format_duration,
    _format_progress_status,
    _report_text,
    _report_writer,
    _runtime_statistics,
    _status_counts,
    build_csv,
    build_markdown_report,
)
from benchmarks.reporting import TABLE_DECIMALS as TABLE_DECIMALS
from benchmarks.reporting import _color_enabled as _color_enabled
from benchmarks.reporting import _fit_log2_linear as _fit_log2_linear
from benchmarks.reporting import _format_extrapolated_log2 as _format_extrapolated_log2
from benchmarks.reporting import _format_table_duration as _format_table_duration
from benchmarks.reporting import _format_table_estimate as _format_table_estimate
from benchmarks.reporting import _median as _median
from benchmarks.reporting import _percentile as _percentile
from benchmarks.reporting import _shorten_error as _shorten_error
from benchmarks.reporting import _shorten_n as _shorten_n
from benchmarks.status import STATUS_ERROR, STATUS_OK, STATUS_TIMEOUT
from benchmarks.worker import _apply_worker_limits as _apply_worker_limits
from benchmarks.worker import (
    _cpu_info,
    _demo_expired,
    _demo_timer,
    _get_mp_context,
    _measure,
    _next_task_id,
    _Outcome,
    _run_demo_fixture,
    _worker_loop,
    format_worker_error,
)
from benchmarks.worker import _peak_rss_kb as _peak_rss_kb
from benchmarks.worker import _worker_sigterm as _worker_sigterm
from benchmarks.worker import _WorkerStop as _WorkerStop
from benchmarks.worker import resource as resource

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
  python3 -m benchmarks.runner --bits "32,40" --algorithms fermat --verbose
  python3 -m benchmarks.runner --list-profiles
  python3 -m benchmarks.runner --list-presets
  python3 -m benchmarks.runner --preset quick --timeout 5 --fail-fast --json-only
  python3 -m benchmarks.runner --bits "32,40" --leaderboard-top 5 --max-failed-rows 5
  echo '{"n": 10403, "algorithms": ["fermat"], "timeout": 5}' | python3 -m benchmarks.runner --worker
"""

_WORKER_START_SECONDS: list[float] = []
_WORKER_MEMORY_LIMIT_MB: int | None = None
_WORKER_CPU_LIMIT_SEC: int | None = None
_NO_ISOLATION = False
_WORKER_TRACEBACK = False


def _format_worker_error(exc: Exception) -> str:
    return format_worker_error(exc, _WORKER_TRACEBACK)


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
        self._tasks = ctx.Queue()
        self._results = ctx.Queue()
        self._proc = ctx.Process(  # type: ignore[attr-defined]
            target=_worker_loop,
            args=(
                self._tasks,
                self._results,
                _WORKER_MEMORY_LIMIT_MB,
                _WORKER_CPU_LIMIT_SEC,
                _WORKER_TRACEBACK,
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
        get_logger().debug("Started isolated worker in %.3fs (pid=%s)", self.startup_sec, self._proc.pid)

    def is_alive(self) -> bool:
        return self._proc.is_alive()

    def run(self, algo_name: str, n: int, timeout: float) -> _Outcome:
        if not self._proc.is_alive():
            return STATUS_ERROR, 0.0, None, "Worker exited without returning a result", None

        task_id = _next_task_id()
        self._tasks.put((task_id, algo_name, n))
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return STATUS_TIMEOUT, timeout, None, None, None
            try:
                reply = self._results.get(timeout=min(remaining, 0.05))
            except queue.Empty:
                if not self._proc.is_alive():
                    return STATUS_ERROR, 0.0, None, "Worker exited without returning a result", None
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
_WORKER_RESTART_REASONS: dict[str, int] = {STATUS_TIMEOUT: 0, "crash": 0}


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
            return STATUS_ERROR, 0.0, None, _format_worker_error(exc), None
    with _WORKER_LOCK:
        if _WORKER is None:
            _WORKER = _WorkerProcess()
        outcome = _WORKER.run(algo_name, n, timeout)
        if outcome[0] == STATUS_TIMEOUT or not _WORKER.is_alive():
            reason = STATUS_TIMEOUT if outcome[0] == STATUS_TIMEOUT else "crash"
            get_logger().debug("Restarting isolated worker (%s) after %s", reason, algo_name)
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
        outcomes: list[_Outcome | None] = [None] * len(tasks)

        def execute(index: int, algo_name: str, n: int, timeout: float) -> None:
            global _WORKER_RESTARTS
            worker = self._free.get()
            try:
                outcome = worker.run(algo_name, n, timeout)
                if outcome[0] == STATUS_TIMEOUT or not worker.is_alive():
                    reason = STATUS_TIMEOUT if outcome[0] == STATUS_TIMEOUT else "crash"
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
            item if item is not None else (STATUS_ERROR, 0.0, None, "Missing parallel result", None)
            for item in outcomes
        ]

    def stop(self) -> None:
        while not self._free.empty():
            self._free.get_nowait().stop()


def run_single_case(
    algo_name: str, category: str, case: BenchmarkCase, timeout: float, *, demo_fixture: bool = False
) -> CaseResult:
    """Run one benchmark case, optionally through the isolated worker, and return its result."""
    if (
        demo_fixture
        and not _NO_ISOLATION
        and algo_name == "fermat"
        and timeout > 0
        and threading.current_thread() is threading.main_thread()
    ):
        if hasattr(signal, "SIGALRM") and signal.getsignal(signal.SIGALRM) is _demo_expired:
            outcome = _run_demo_fixture(case.n, timeout, _WORKER_TRACEBACK)
        else:
            # Standalone callers do not have a series-wide handler.
            with _demo_timer(True) as available:
                outcome = (
                    _run_demo_fixture(case.n, timeout, _WORKER_TRACEBACK)
                    if available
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


def load_cases_from_csv(path: Path) -> list[BenchmarkCase]:
    """Read test numbers from the first column or an 'n' header column of a CSV file."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ValueError(f"could not read file: {exc}") from exc
    rows = [
        (idx, row)
        for idx, row in enumerate(csv.reader(io.StringIO(text)), start=1)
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
            raise ValueError("header must contain an 'n' column") from None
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


@lru_cache(maxsize=1)
def _interactive_encoder():
    # Keep optional JSON support out of the startup path for isolated workers.
    try:
        import orjson
    except ImportError:
        return lambda payload: json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return orjson.dumps


def _parse_worker_request(payload: object, default_timeout: float) -> tuple[int, list[str], float]:
    """Validate one JSON request for the persistent --worker server mode."""
    if not isinstance(payload, dict):
        raise ValueError("request must be a JSON object")
    raw_n = payload.get("n")
    if isinstance(raw_n, bool):
        raise ValueError("n must be an integer >= 4")
    if isinstance(raw_n, int):
        n = raw_n
    elif isinstance(raw_n, str) and raw_n.strip().isdigit():
        n = int(raw_n.strip())
    else:
        raise ValueError("n must be an integer >= 4")
    if n < 4:
        raise ValueError("n must be >= 4")
    raw_algorithms = payload.get("algorithms", "all")
    if isinstance(raw_algorithms, str):
        raw_names = [name.strip() for name in raw_algorithms.split(",") if name.strip()]
        selection = raw_algorithms
    elif isinstance(raw_algorithms, list) and raw_algorithms and all(isinstance(item, str) for item in raw_algorithms):
        raw_names = [item.strip() for item in raw_algorithms]
        selection = ",".join(raw_names)
    else:
        raise ValueError("algorithms must be 'all', a comma-separated string or a non-empty list of names")
    if raw_names and selection.strip().lower() != "all":
        duplicates = sorted({name for name in raw_names if raw_names.count(name) > 1})
        if duplicates:
            raise ValueError(f"algorithms has duplicate names: {', '.join(duplicates)}")
    names = [algo.name for algo in get_algorithms(selection)]
    raw_timeout = payload.get("timeout", default_timeout)
    if isinstance(raw_timeout, bool) or not isinstance(raw_timeout, (int, float)):
        raise ValueError("timeout must be a positive number")
    timeout = float(raw_timeout)
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a positive number")
    return n, names, timeout


def _run_worker_server(stdin: TextIO, stdout: TextIO, default_timeout: float) -> int:
    """Serve JSON-line requests with one persistent isolated worker process.

    Each input line is a JSON object: ``{"id": ..., "n": int, "algorithms":
    "all" | [names], "timeout": seconds}``. ``id`` and ``timeout`` are optional;
    the CLI ``--timeout`` is the default. Each response is one JSON line with
    ``ok``, ``results``, ``worker_restarts`` and ``worker_pid`` (or ``error``).
    A timeout or crash replaces the worker before the next request.
    """
    while True:
        raw_line = stdin.readline()
        if raw_line == "":
            return 0
        line = raw_line.strip()
        if not line:
            continue
        request_id: object = None
        try:
            try:
                payload = json.loads(line)
            except ValueError as exc:
                raise ValueError(f"invalid JSON: {exc}") from exc
            if isinstance(payload, dict):
                request_id = payload.get("id")
            n, names, timeout = _parse_worker_request(payload, default_timeout)
            rows: list[dict[str, object]] = []
            for name in names:
                status, elapsed, factors, error, peak_rss_kb = _run_isolated(name, n, timeout)
                rows.append(
                    {
                        "algorithm": name,
                        "status": status,
                        "elapsed_sec": elapsed,
                        "factors": factors,
                        "error": error,
                        "peak_rss_kb": peak_rss_kb,
                    }
                )
            worker = _WORKER
            response: dict[str, object] = {
                "id": request_id,
                "ok": True,
                "n": str(n),
                "results": rows,
                "worker_restarts": _WORKER_RESTARTS,
                "worker_pid": worker._proc.pid if worker is not None else None,
            }
            get_logger().debug("Answered worker request %r for n=%s", request_id, n)
        except ValueError as exc:
            response = {"id": request_id, "ok": False, "error": str(exc)}
        except Exception as exc:
            get_logger().debug("Worker request %r failed", request_id, exc_info=True)
            response = {"id": request_id, "ok": False, "error": f"{type(exc).__name__}: {exc}"}
        stdout.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
        stdout.flush()


def main() -> None:
    """Parse CLI arguments and run the benchmark, report writer and output files."""
    global _WORKER_RESTARTS, _WORKER_MEMORY_LIMIT_MB, _WORKER_CPU_LIMIT_SEC, _NO_ISOLATION
    global _WORKER_TRACEBACK
    parser = argparse.ArgumentParser(
        description="Run RSA factorization benchmarks.",
        epilog=CLI_EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--demo-2048",
        action="store_true",
        help="Use synthetic 2048-bit close-prime examples with Fermat. Overrides bits, profile and algorithms.",
    )
    parser.add_argument("--bits", default="32,40,48,56,64", help="Comma-separated RSA bit sizes")
    parser.add_argument(
        "--bits-file",
        default=None,
        help="Read bit sizes from a file (comma, space or newline separated; # comments skipped).",
    )
    parser.add_argument(
        "--input-csv",
        default=None,
        metavar="PATH",
        help="Read test numbers from a CSV file (first column or an 'n' header column).",
    )
    parser.add_argument(
        "--dataset-cache",
        default=None,
        metavar="DIR",
        help="Cache generated test suites as JSON in DIR and reuse them for equal parameters.",
    )
    parser.add_argument(
        "--warmup",
        action="store_true",
        help="Run one untimed warmup case per algorithm before the measured cases.",
    )
    parser.add_argument(
        "--leaderboard-sort",
        choices=["wins", "max_bits"],
        default="wins",
        help="Leaderboard order: wins (default) or max_bits.",
    )
    parser.add_argument(
        "--lang",
        choices=["de", "en"],
        default=None,
        help="Language of the Markdown report: de or en (default: RSAKNACKER_LANG or de).",
    )
    parser.add_argument(
        "--fail-fast",
        action="store_true",
        help="Stop the series after the first timeout (serial runs).",
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Write only latest.json (and CSV when requested) without a Markdown report.",
    )
    parser.add_argument(
        "--max-failed-rows",
        type=int,
        default=20,
        help="Maximum failed-case rows in the Markdown report (default: 20).",
    )
    parser.add_argument(
        "--leaderboard-top",
        type=int,
        default=None,
        help="Show only the top N entries in the Markdown leaderboard.",
    )
    parser.add_argument(
        "--color",
        choices=["auto", "always", "never"],
        default="auto",
        help="Color terminal progress output: auto (TTY only, default), always or never.",
    )
    parser.add_argument(
        "--compare",
        default=None,
        metavar="PATH",
        help="Compare results against an earlier latest.json and add a diff table.",
    )
    parser.add_argument(
        "--memory-limit-mb",
        type=int,
        default=None,
        help="Set a memory limit (RLIMIT_AS) in the worker process (POSIX only).",
    )
    parser.add_argument(
        "--cpu-limit-sec",
        type=int,
        default=None,
        help="Set a CPU time limit (RLIMIT_CPU) in the worker process (POSIX only).",
    )
    parser.add_argument(
        "--no-isolation",
        action="store_true",
        help="Run cases in the main process without worker isolation or timeout (debugging).",
    )
    parser.add_argument(
        "--worker-traceback",
        action="store_true",
        help="Store the full Python traceback in the JSON error text when a worker case fails.",
    )
    parser.add_argument(
        "--worker",
        action="store_true",
        help="Read JSON-line requests from stdin and answer each with one JSON line using one persistent worker.",
    )
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        default=None,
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
        "--interactive",
        action="store_true",
        help="Keep the demo open and press Enter to run another full series without restarting Python.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    parser.add_argument("--output-dir", default="results", help="Directory for JSON & Markdown output")
    parser.add_argument("--version", action="version", version=f"RSAKnacker {RUNNER_VERSION}")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate the test suite and print its cases without running measurements.",
    )
    verbosity = parser.add_mutually_exclusive_group()
    verbosity.add_argument("--quiet", action="store_true", help="Suppress per-case lines and the report on stdout.")
    verbosity.add_argument(
        "--verbose", action="store_true", help="Log extra worker and preparation details for debugging."
    )
    parser.add_argument("--csv", action="store_true", help="Also write results.csv with one row per case.")
    parser.add_argument(
        "--compact-json",
        action="store_true",
        help="Write latest.json without indentation to reduce its size.",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=1,
        help="Worker processes running cases in parallel (default: 1). "
        "Values > 1 are marked as parallel in the report and distort single timings.",
    )
    parser.add_argument(
        "--list-algorithms",
        action="store_true",
        help="List all registered algorithms with category and description, then exit.",
    )
    parser.add_argument(
        "--list-profiles",
        action="store_true",
        help="List all key-generation profiles with description, then exit.",
    )
    parser.add_argument(
        "--list-presets",
        action="store_true",
        help="List all bit-size presets with their bit sizes, then exit.",
    )
    args = parser.parse_args()
    configure_logging(quiet=args.quiet or args.worker, verbose=args.verbose and not args.worker)
    logger = get_logger()

    if args.list_algorithms:
        for algo in get_algorithms("all"):
            logger.info("%-22s %-8s %s", algo.name, algo.category, algo.description)
        return
    if args.list_profiles:
        for profile, description in PROFILES.items():
            logger.info("%-14s %s", profile, description)
        return
    if args.list_presets:
        for preset_name in sorted(PRESETS):
            logger.info("%-10s %s", preset_name, ",".join(str(size) for size in PRESETS[preset_name]))
        return
    if args.lang is None:
        env_lang = os.environ.get("RSAKNACKER_LANG", "").strip().lower()
        args.lang = env_lang if env_lang in ("de", "en") else "de"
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
    if args.max_failed_rows < 1:
        parser.error("--max-failed-rows must be positive")
    if args.leaderboard_top is not None and args.leaderboard_top < 1:
        parser.error("--leaderboard-top must be positive")
    args.output_dir = os.path.expanduser(args.output_dir)
    if Path(args.output_dir).is_file():
        parser.error(f"--output-dir must be a directory, not a file: {args.output_dir}")
    if args.no_isolation and args.jobs > 1:
        logger.warning("--jobs is ignored with --no-isolation; running in the main process.")
    _WORKER_MEMORY_LIMIT_MB = args.memory_limit_mb
    _WORKER_CPU_LIMIT_SEC = args.cpu_limit_sec
    _NO_ISOLATION = args.no_isolation
    _WORKER_TRACEBACK = args.worker_traceback
    preload_native_library()
    logger.debug("Native library: %s", native_status())
    if args.worker:
        if args.demo_2048 or args.interactive or args.repeat != 1 or args.dry_run:
            parser.error("--worker cannot be combined with --demo-2048, --repeat, --interactive or --dry-run")
        try:
            _run_worker_server(sys.stdin, sys.stdout, args.timeout)
        except KeyboardInterrupt:
            logger.error("Aborted.")
        finally:
            _shutdown_worker()
        return
    if args.repeat != 1 and not args.demo_2048:
        parser.error("--repeat requires --demo-2048")
    if args.interactive and not args.demo_2048:
        parser.error("--interactive requires --demo-2048")
    compare_payload: dict | None = None
    if args.compare:
        compare_path = Path(args.compare)
        if compare_path.is_dir():
            compare_path = compare_path / "latest.json"
        try:
            compare_payload = json.loads(compare_path.read_text(encoding="utf-8"))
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
    logger.debug("Resolved algorithms: %s", ", ".join(algo_names))
    prep_start = time.perf_counter()
    use_fixtures = args.demo_2048 and args.seed == 42 and 1 <= args.samples <= 3
    cases: Sequence[BenchmarkCase]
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
        cases = [BenchmarkCase(2048, "close_primes", i, int(n)) for i, n in enumerate(inputs[: args.samples], 1)]
        if len(cases) != args.samples or any(c.n.bit_length() != 2048 for c in cases):
            raise ValueError("Invalid 2048-bit demo inputs")
    else:

        def show_generation_progress(done: int, total: int) -> None:
            logger.info("Erzeuge Fall %d von %d", done, total)

        cases = generate_suite(
            bit_sizes=bit_sizes,
            samples=args.samples,
            profile=args.profile,
            seed=args.seed,
            cache_dir=args.dataset_cache,
            progress=None if args.quiet or args.dry_run else show_generation_progress,
        )
    prep_seconds = time.perf_counter() - prep_start
    logger.debug("Prepared %d cases in %s", len(cases), _format_duration(prep_seconds))

    if args.dry_run:
        for case in cases:
            logger.info("[%s | %3d-bit | #%d] n=%s", case.profile, case.bits, case.sample_index, case.n)
        logger.info(
            "Dry run: %d cases, %d algorithms, timeout %gs, preparation %s",
            len(cases),
            len(algo_names),
            args.timeout,
            _format_duration(prep_seconds),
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
                logger.error("Aborted.")
                return
            md_report = _write_results(
                args,
                bit_sizes,
                algo_names,
                profiles,
                results,
                use_fixtures,
                prep_seconds,
                write_report,
                compare_payload,
            )
            if not wrote_step_summary:
                step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
                if step_summary and md_report:
                    with open(step_summary, "a", encoding="utf-8") as fh:
                        fh.write(md_report + "\n")
                wrote_step_summary = True
            if not args.interactive:
                return
            duration = _format_duration(time.perf_counter() - start)
            logger.info("Testserie inklusive Berichten in %s abgeschlossen. Enter wiederholt, q beendet.", duration)
            try:
                if input().strip():
                    return
            except (EOFError, KeyboardInterrupt):
                _shutdown_worker()
                return


def _run_warmup(args: argparse.Namespace, algo_names: list[str], cases: Sequence[BenchmarkCase], timed: bool) -> None:
    if not args.warmup or not cases:
        return
    warmup_case = cases[0]
    for name in algo_names:
        run_single_case(name, ALGORITHMS[name].category, warmup_case, timeout=args.timeout, demo_fixture=timed)


def _run_cases(
    args: argparse.Namespace,
    bit_sizes: list[int],
    algo_names: list[str],
    profiles: list[str],
    cases: Sequence[BenchmarkCase],
    timed: bool,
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
                                status=STATUS_TIMEOUT,
                                elapsed_sec=args.timeout,
                            )
                        )
                    continue

                algo_bit_results: list[CaseResult] = []
                for run_index in range(1, args.repeat + 1):
                    label = f"Run {run_index}/{args.repeat} | " if args.repeat > 1 else ""
                    for case in bit_cases:
                        progress += 1
                        res = run_single_case(algo.name, algo.category, case, timeout=args.timeout, demo_fixture=timed)
                        res.run_index = run_index
                        if not args.quiet and (not args.interactive or res.status != STATUS_OK):
                            get_logger().info(
                                "Fall %d von %d | [%s%s | %3d-bit | #%d] %-22s -> %s (%s)",
                                progress,
                                total_cases,
                                label,
                                prof,
                                bits,
                                case.sample_index,
                                algo.name,
                                _format_progress_status(res.status, args.color),
                                _format_duration(res.elapsed_sec),
                            )
                        results.append(res)
                        algo_bit_results.append(res)
                        if args.fail_fast and res.status == STATUS_TIMEOUT:
                            return results

                if algo_bit_results and all(r.status == STATUS_TIMEOUT for r in algo_bit_results):
                    timed_out_bit[(algo.name, prof)] = bits

    return results


def _run_cases_parallel(
    args: argparse.Namespace,
    bit_sizes: list[int],
    algo_names: list[str],
    profiles: list[str],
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
        zip(entries, outcomes, strict=True), start=1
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
            get_logger().info(
                "Fall %d von %d | [parallel %s | %3d-bit | #%d] %-22s -> %s (%s)",
                progress,
                total_cases,
                prof,
                bits,
                case.sample_index,
                name,
                _format_progress_status(res.status, args.color),
                _format_duration(elapsed),
            )
        results.append(res)
    return results


def _write_results(
    args: argparse.Namespace,
    bit_sizes: list[int],
    algo_names: list[str],
    profiles: list[str],
    results: list[CaseResult],
    use_fixtures: bool,
    prep_seconds: float,
    write_report: Callable[[str, bytes], None],
    compare_payload: dict[str, object] | None = None,
) -> str:
    parallel = args.jobs > 1 and not args.demo_2048
    comparison = (
        _compare_results(results, compare_payload["results"])  # type: ignore[arg-type]
        if compare_payload is not None
        else None
    )
    # latest.json schema (JSON_SCHEMA_VERSION = 1):
    #   schema_version   int    schema revision for this payload layout.
    #   timestamp_utc    str    ISO-8601 UTC time when the run finished.
    #   preparation_sec  float  seconds spent generating or loading the test cases.
    #   config           object CLI inputs: input_source, dataset_cache, bits,
    #                          algorithms, preset, parallel, jobs, profile, timeout,
    #                          samples, repeat, seed, warmup, leaderboard_sort, lang,
    #                          color, verbose, memory/cpu limits, isolation and traceback flags.
    #   environment      object Runner, Python, CPU, worker and native-library data.
    #   results          list   one object per measured case: algorithm, category,
    #                          profile, bits, sample_index, run_index, n, status,
    #                          elapsed_sec, factors, error, peak_rss_kb.
    #   statistics       object per algorithm: ok_count, median_sec, p50_sec, p95_sec.
    #   comparison       list   optional diff rows when --compare is used.
    json_payload: dict[str, object] = {
        "schema_version": JSON_SCHEMA_VERSION,
        "timestamp_utc": datetime.now(UTC).isoformat(),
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
            "fail_fast": args.fail_fast,
            "json_only": args.json_only,
            "max_failed_rows": args.max_failed_rows,
            "leaderboard_top": args.leaderboard_top,
            "leaderboard_sort": args.leaderboard_sort,
            "lang": args.lang,
            "color": args.color,
            "verbose": args.verbose,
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
            if _WORKER_START_SECONDS
            else None,
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "algorithm_import_sec": round(IMPORT_TIME_SEC, 6),
            "native_load_sec": native_status()["load_sec"],
            "native_library": native_status(),
            **_cpu_info(),
        },
        "status_counts": _status_counts(results),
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
    if args.json_only:
        get_logger().debug("Wrote latest.json to %s without a Markdown report", args.output_dir)
        return ""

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
        max_failed_rows=args.max_failed_rows,
        leaderboard_limit=args.leaderboard_top,
    )
    if args.demo_2048:
        report_text = _report_text(args.lang)
        source_key = "prep_source_fixtures" if use_fixtures else "prep_source_generated"
        source = report_text[source_key]
        if args.repeat > 1:
            passed = sum(r.status == STATUS_OK for r in results)
            md_report += (
                "\n"
                + report_text["runs"].format(
                    repeat=args.repeat, samples=args.samples, passed=passed, total=len(results)
                )
                + "\n"
            )
        md_report += (
            "\n" + report_text["prep_note"].format(source=source, duration=_format_duration(prep_seconds)) + "\n"
        )
    write_report("summary.md", md_report.encode("utf-8"))
    get_logger().debug("Wrote latest.json and summary.md to %s", args.output_dir)
    if not args.quiet:
        get_logger().info("\n%s", md_report)
    return md_report


if __name__ == "__main__":
    main()
