"""Isolated worker execution helpers for the benchmark runner."""

from __future__ import annotations

import itertools
import os
import platform
import signal
import subprocess
import sys
import threading
import time
import traceback
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import TYPE_CHECKING

try:
    import resource
except ImportError:  # pragma: no cover - Windows has no resource module
    resource = None  # type: ignore[assignment]

if TYPE_CHECKING:
    import multiprocessing as mp

from algorithms import ALGORITHMS, get_algorithms
from algorithms.base import verify_factors
from algorithms.cpp_factorizers import preload_native_library
from benchmarks.reporting import _decimal
from benchmarks.status import STATUS_ERROR, STATUS_FAILED, STATUS_OK, STATUS_TIMEOUT

_Outcome = tuple[str, float, list[str] | None, str | None, int | None]
_TASK_IDS = itertools.count(1)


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
                out = subprocess.run(["sysctl", "-n", key], capture_output=True, text=True, timeout=1, check=False)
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
        return STATUS_FAILED, elapsed, None, f"Invalid result: {res}", peak
    return STATUS_OK, elapsed, [_decimal(p) for p in sorted(res)], None, peak


def _next_task_id() -> int:
    return next(_TASK_IDS)


class _WorkerStop(Exception):
    pass


def _worker_sigterm(signum, frame):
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


def format_worker_error(exc: Exception, traceback_enabled: bool = False) -> str:
    """Format a worker exception as a short message or full traceback."""
    if traceback_enabled:
        return "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    return f"{type(exc).__name__}: {exc}"


def _worker_loop(
    tasks: mp.Queue,
    results: mp.Queue,
    memory_limit_mb: int | None = None,
    cpu_limit_sec: int | None = None,
    traceback_enabled: bool = False,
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
                results.put((task_id, STATUS_ERROR, 0.0, None, format_worker_error(exc, traceback_enabled), None))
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
        enabled
        and hasattr(signal, "setitimer")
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


def _run_demo_fixture(n: int, timeout: float, traceback_enabled: bool = False) -> _Outcome:
    try:
        signal.setitimer(signal.ITIMER_REAL, timeout)
        return _measure("fermat", n)
    except TimeoutError:
        return STATUS_TIMEOUT, timeout, None, None, _peak_rss_kb()
    except Exception as exc:
        return STATUS_ERROR, 0.0, None, format_worker_error(exc, traceback_enabled), None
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
