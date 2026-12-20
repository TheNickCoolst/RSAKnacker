from __future__ import annotations

import ctypes
from pathlib import Path
import shutil
import subprocess

from algorithms.base import Factorizer
from benchmarks.dataset import is_probable_prime

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC_PATH = _REPO_ROOT / "native" / "fast_factor.cpp"
_SO_PATH = _REPO_ROOT / "native" / "libfast_factor.so"
_BIN_PATH = _REPO_ROOT / "native" / "fast_factor"

_LIB_CACHE: ctypes.CDLL | None = None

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
}


def _load_shared_lib() -> ctypes.CDLL | None:
    global _LIB_CACHE
    if _LIB_CACHE is not None:
        return _LIB_CACHE

    if not _SO_PATH.exists():
        if not _SRC_PATH.exists() or shutil.which("g++") is None:
            return None
        subprocess.run(
            [
                "g++",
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
            check=True,
        )

    lib = ctypes.CDLL(str(_SO_PATH))
    lib.factor_cstr.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
    lib.factor_cstr.restype = ctypes.c_int
    _LIB_CACHE = lib
    return lib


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
    name = "cpp_pollard_rho"
    description = "Native C++20 64/128/256-bit CIOS Montgomery Brent Pollard-Rho via zero-overhead ctypes."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("rho", n)


class CppParallelRhoIdea(Factorizer):
    name = "idea_cpp_parallel_rho"
    description = "Native C++20 Multi-Core 64/128/256-bit Montgomery Pollard-Rho + Bitmask-Fermat probe."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("parallel", n)


class CppIlpRhoIdea(Factorizer):
    name = "idea_cpp_ilp_rho"
    description = "Native C++20 4-Way Superscalar ILP Multi-Core Montgomery Pollard-Rho (16 parallel streams)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("ilp_rho", n)


class CppSqufofIdea(Factorizer):
    name = "idea_cpp_squfof"
    description = "Native C++20 Shanks SQUFOF (32-bit L1-cache + 99.2% QR bitmask square filter)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("squfof", n)


class CppHartIdea(Factorizer):
    name = "idea_cpp_hart"
    description = "Native C++20 Hart's One-Line Factorizer with 99.2% QR bitmask square filter."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("hart", n)


class CppPm1Idea(Factorizer):
    name = "idea_cpp_pm1"
    description = "Native C++20 64/128/256-bit CIOS Montgomery Pollard p-1 (cracks up to 250-bit smooth RSA)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("pm1", n)


class CppQuadraticSieveIdea(Factorizer):
    name = "idea_cpp_qs"
    description = "Native C++20 Multi-Core 1-LP Single-Polynomial Quadratic Sieve + Zero-UB SWAR 0x80 scan."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("qs", n)


class CppMpqsIdea(Factorizer):
    name = "idea_cpp_mpqs"
    description = "Native C++20 Multi-Core 1-LP MPQS + Knuth-Schroeppel + Zero-UB SWAR 0x80 scan."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("mpqs", n)


class CppSiqsIdea(Factorizer):
    name = "idea_cpp_siqs"
    description = "Native C++20 Multi-Core 1-LP SIQS (Gray-Code + Barrett u64 trial div + lock-free batching)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("siqs", n)


class CppEcmIdea(Factorizer):
    name = "idea_cpp_ecm"
    description = "Native C++20 Multi-Core 64/128/256-bit CIOS Montgomery Elliptic Curve Method."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("ecm", n)


class CppUberHybridIdea(Factorizer):
    name = "idea_cpp_uber_hybrid"
    description = "Native C++20 Multi-Core Race (up to 250-bit): Bitmask-Fermat + SQUFOF + SIQS + 4-Way ILP Rho + Mont256 ECM."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("uber", n)
