from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

from algorithms.base import Factorizer

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC_PATH = _REPO_ROOT / "native" / "fast_factor.cpp"
_BIN_PATH = _REPO_ROOT / "native" / "fast_factor"


def ensure_native_binary() -> Path | None:
    if _BIN_PATH.exists():
        return _BIN_PATH
    if not _SRC_PATH.exists() or shutil.which("g++") is None:
        return None
    subprocess.run(
        ["g++", "-O3", "-pthread", "-std=c++20", str(_SRC_PATH), "-o", str(_BIN_PATH)],
        check=True,
    )
    return _BIN_PATH


def _run_native(mode: str, n: int) -> tuple[int, int] | None:
    if n.bit_length() > 126:
        return None
    binary = ensure_native_binary()
    if binary is None:
        return None
    proc = subprocess.run(
        [str(binary), mode, str(n)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    parts = proc.stdout.strip().split()
    if len(parts) != 2:
        return None
    return int(parts[0]), int(parts[1])


class CppPollardRhoFactorizer(Factorizer):
    name = "cpp_pollard_rho"
    description = "Native C++20 128-bit Brent Pollard-Rho (single-threaded turbo baseline)."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("rho", n)


class CppParallelRhoIdea(Factorizer):
    name = "idea_cpp_parallel_rho"
    description = "Native C++20 multi-core Pollard-Rho race + instant Fermat probe across all CPU threads."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("parallel", n)
