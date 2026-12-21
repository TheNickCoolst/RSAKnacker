from __future__ import annotations

import ctypes
import hashlib
import shutil
import subprocess
import time
from pathlib import Path

from algorithms.base import Factorizer
from benchmarks.dataset import is_probable_prime

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC_PATH = _REPO_ROOT / "native" / "fast_factor.cpp"
_SO_PATH = _REPO_ROOT / "native" / "libfast_factor.so"
_BIN_PATH = _REPO_ROOT / "native" / "fast_factor"

_LIB_CACHE: ctypes.CDLL | None = None
NATIVE_VERSION = "1.0"
_NATIVE_PRELOADED = False
_NATIVE_LOAD_SEC: float | None = None
_NATIVE_LOAD_ERROR: str | None = None

_MODE_MAP = {
    "rho": 0,
    "parallel": 1,
    "squfof": 2,
    "qs": 3,
    "uber": 4,
    "ecm": 5,
    "mpqs": 6,
    "siqs": 7,
    "hart": 8,
    "pm1": 9,
    "ilp_rho": 10,
    "trial": 11,
}


def _load_shared_lib() -> ctypes.CDLL | None:
    global _LIB_CACHE
    if _LIB_CACHE is not None:
        return _LIB_CACHE

    if not _SO_PATH.exists():
        if _BIN_PATH.exists():
            return None
        if not _SRC_PATH.exists():
            raise RuntimeError(
                f"Native C++ library missing: {_SO_PATH} and source {_SRC_PATH} were not found. "
                "Build native/libfast_factor.so with g++ or restore native/fast_factor.cpp."
            )
        compiler = shutil.which("g++")
        if compiler is None:
            raise RuntimeError(
                "Native C++ library missing: native/libfast_factor.so was not found and no C++ "
                "compiler (g++) is available. Install g++ or build the library manually: "
                "g++ -O3 -march=native -flto -funroll-loops -pthread -std=c++20 -shared -fPIC "
                "-DBUILD_SHARED_LIB native/fast_factor.cpp -o native/libfast_factor.so"
            )
        proc = subprocess.run(
            [
                compiler,
                "-O3",
                "-march=native",
                "-flto",
                "-funroll-loops",
                "-pthread",
                "-std=c++20",
                "-shared",
                "-fPIC",
                "-DBUILD_SHARED_LIB",
                str(_SRC_PATH),
                "-o",
                str(_SO_PATH),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            detail = proc.stderr.strip() or f"g++ exited with code {proc.returncode}"
            raise RuntimeError(f"Native C++ library build failed: {detail}")

    lib = ctypes.CDLL(str(_SO_PATH))
    lib.factor_cstr.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
    lib.factor_cstr.restype = ctypes.c_int
    _LIB_CACHE = lib
    return lib


def preload_native_library() -> float | None:
    """Load the native C++ library once and return the load duration in seconds."""
    global _NATIVE_PRELOADED, _NATIVE_LOAD_SEC, _NATIVE_LOAD_ERROR
    if _NATIVE_PRELOADED:
        return _NATIVE_LOAD_SEC
    started = time.perf_counter()
    try:
        _load_shared_lib()
        _NATIVE_LOAD_ERROR = None
    except Exception as exc:
        _NATIVE_LOAD_ERROR = str(exc)
    _NATIVE_LOAD_SEC = time.perf_counter() - started
    _NATIVE_PRELOADED = True
    return _NATIVE_LOAD_SEC


def native_status() -> dict[str, object]:
    """Return version, fingerprint, mode, load time and error of the native library."""
    fingerprint = None
    target = _SO_PATH if _SO_PATH.exists() else _SRC_PATH
    if target.exists():
        try:
            fingerprint = hashlib.sha256(target.read_bytes()).hexdigest()[:16]
        except OSError:
            fingerprint = None
    mode = "shared" if _LIB_CACHE is not None else ("binary" if _BIN_PATH.exists() else "none")
    return {
        "version": NATIVE_VERSION,
        "fingerprint": fingerprint,
        "mode": mode,
        "loaded": mode != "none",
        "load_sec": round(_NATIVE_LOAD_SEC, 6) if _NATIVE_LOAD_SEC is not None else None,
        "error": _NATIVE_LOAD_ERROR,
    }


def _run_native(mode_name: str, n: int) -> tuple[int, int] | None:
    # Native engines can loop forever on tiny numbers, primes and negative input.
    # Reject them before the C++ code sees the value.
    if not isinstance(n, int) or isinstance(n, bool) or n < 4 or n.bit_length() >= 250:
        return None
    if is_probable_prime(n):
        return None

    mode_id = _MODE_MAP[mode_name]
    lib = _load_shared_lib()
    if lib is not None:
        out_buf = ctypes.create_string_buffer(256)
        ok = lib.factor_cstr(str(n).encode("ascii"), mode_id, 0, out_buf, 256)
        if ok:
            p = int(out_buf.value.decode("ascii"))
            if 1 < p < n and n % p == 0:
                return p, n // p
        return None

    if _BIN_PATH.exists():
        proc = subprocess.run([str(_BIN_PATH), mode_name, str(n)], capture_output=True, text=True, check=False)
        if proc.returncode == 0:
            parts = proc.stdout.strip().split()
            if parts:
                p = int(parts[0])
                if 1 < p < n and n % p == 0:
                    return p, n // p
    return None


class CppPollardRhoFactorizer(Factorizer):
    """Native C++20 CIOS Montgomery Pollard-Rho baseline."""

    name = "cpp_pollard_rho"
    description = "Native C++20 64/128/256-bit CIOS Montgomery Brent Pollard-Rho via zero-overhead ctypes."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native Pollard-Rho engine."""
        return _run_native("rho", n)


class CppTrialDivisionIdea(Factorizer):
    """Native C++20 trial-division idea up to sqrt(n)."""

    name = "idea_cpp_trial_division"
    description = "Native C++20 trial division up to sqrt(n) for <=123-bit inputs (idea, not a baseline)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with native trial division."""
        return _run_native("trial", n)


class CppParallelRhoIdea(Factorizer):
    """Native C++20 multi-core parallel Rho and Fermat probe idea."""

    name = "idea_cpp_parallel_rho"
    description = "Native C++20 Multi-Core 64/128/256-bit Montgomery Pollard-Rho + Bitmask-Fermat probe."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native parallel Pollard-Rho idea."""
        return _run_native("parallel", n)


class CppIlpRhoIdea(Factorizer):
    """Native C++20 4-way superscalar ILP Rho idea."""

    name = "idea_cpp_ilp_rho"
    description = "Native C++20 4-Way Superscalar ILP Multi-Core Montgomery Pollard-Rho (16 parallel streams)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native 4-way ILP Rho idea."""
        return _run_native("ilp_rho", n)


class CppSqufofIdea(Factorizer):
    """Native C++20 Shanks SQUFOF idea."""

    name = "idea_cpp_squfof"
    description = "Native C++20 Shanks SQUFOF (32-bit L1-cache + 99.2% QR bitmask square filter)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native SQUFOF idea."""
        return _run_native("squfof", n)


class CppHartIdea(Factorizer):
    """Native C++20 Hart one-line factorizer idea."""

    name = "idea_cpp_hart"
    description = "Native C++20 Hart's One-Line Factorizer with 99.2% QR bitmask square filter."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native Hart one-line factorizer."""
        return _run_native("hart", n)


class CppPm1Idea(Factorizer):
    """Native C++20 CIOS Montgomery Pollard p-1 idea."""

    name = "idea_cpp_pm1"
    description = "Native C++20 64/128/256-bit CIOS Montgomery Pollard p-1 (cracks up to 250-bit smooth RSA)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native Pollard p-1 idea."""
        return _run_native("pm1", n)


class CppQuadraticSieveIdea(Factorizer):
    """Native C++20 single-polynomial quadratic sieve idea."""

    name = "idea_cpp_qs"
    description = "Native C++20 Multi-Core 1-LP Single-Polynomial Quadratic Sieve + Zero-UB SWAR 0x80 scan."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native single-polynomial QS idea."""
        return _run_native("qs", n)


class CppMpqsIdea(Factorizer):
    """Native C++20 multi-polynomial quadratic sieve idea."""

    name = "idea_cpp_mpqs"
    description = "Native C++20 Multi-Core 1-LP MPQS + Knuth-Schroeppel + Zero-UB SWAR 0x80 scan."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native MPQS idea."""
        return _run_native("mpqs", n)


class CppSiqsIdea(Factorizer):
    """Native C++20 self-initializing quadratic sieve idea."""

    name = "idea_cpp_siqs"
    description = "Native C++20 Multi-Core 1-LP SIQS (Gray-Code + Barrett u64 trial div + lock-free batching)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native SIQS idea."""
        return _run_native("siqs", n)


class CppEcmIdea(Factorizer):
    """Native C++20 CIOS Montgomery ECM idea."""

    name = "idea_cpp_ecm"
    description = "Native C++20 Multi-Core 64/128/256-bit CIOS Montgomery Elliptic Curve Method."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native ECM idea."""
        return _run_native("ecm", n)


class CppUberHybridIdea(Factorizer):
    """Native C++20 multi-core race of several factorization ideas."""

    name = "idea_cpp_uber_hybrid"
    description = (
        "Native C++20 Multi-Core Race (up to 250-bit): Bitmask-Fermat + SQUFOF + SIQS + 4-Way ILP Rho + Mont256 ECM."
    )
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the native multi-engine hybrid race."""
        return _run_native("uber", n)
