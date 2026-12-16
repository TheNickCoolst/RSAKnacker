from __future__ import annotations

import ctypes
from pathlib import Path
import shutil
import subprocess

from algorithms.base import Factorizer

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
    "ecm_s2": 11,
    "godmode": 12,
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
    if n.bit_length() >= 124:
        return None

    mode_id = _MODE_MAP[mode_name]
    lib = _load_shared_lib()
    if lib is not None:
        out_buf = ctypes.create_string_buffer(128)
        ok = lib.factor_cstr(str(n).encode("ascii"), mode_id, 0, out_buf, 128)
        if ok:
            p = int(out_buf.value.decode("ascii"))
            if 1 < p < n and n % p == 0:
                return p, n // p
        return None

    if _BIN_PATH.exists():
        proc = subprocess.run([str(_BIN_PATH), mode_name, str(n)], capture_output=True, text=True, check=False)
        if proc.returncode == 0:
            parts = proc.stdout.strip().split()
            if len(parts) == 2:
                return int(parts[0]), int(parts[1])
    return None


class CppPollardRhoFactorizer(Factorizer):
    name = "cpp_pollard_rho"
    description = "Native C++20 64/128-bit Montgomery Brent Pollard-Rho via zero-overhead ctypes."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("rho", n)


class CppParallelRhoIdea(Factorizer):
    name = "idea_cpp_parallel_rho"
    description = "Native C++20 Multi-Core Montgomery Pollard-Rho + Binary GCD + Bitmask-Fermat probe."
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
    description = "Native C++20 64/128-bit Montgomery Pollard p-1 (blazingly fast on smooth primes)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("pm1", n)


class CppQuadraticSieveIdea(Factorizer):
    name = "idea_cpp_qs"
    description = "Native C++20 Multi-Core 1-LP Single-Polynomial Quadratic Sieve + AVX2 32-Byte Scanner."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("qs", n)


class CppMpqsIdea(Factorizer):
    name = "idea_cpp_mpqs"
    description = "Native C++20 Multi-Core 1-LP MPQS + Knuth-Schroeppel + AVX2 32-Byte Scanner."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("mpqs", n)


class CppSiqsIdea(Factorizer):
    name = "idea_cpp_siqs"
    description = "Native C++20 Multi-Core 1-LP SIQS (AVX2 32-Byte Scan + Branchless Gray-Code + Barrett u64)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("siqs", n)


class CppEcmIdea(Factorizer):
    name = "idea_cpp_ecm"
    description = "Native C++20 Multi-Core Montgomery ECM Stage 1 (64/128-bit Montgomery ladder)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("ecm", n)


class CppEcmStage2Idea(Factorizer):
    name = "idea_cpp_ecm_s2"
    description = "Native C++20 Multi-Core 2-Stage Montgomery ECM (Stage 1 + Stage 2 prime continuation)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("ecm_s2", n)


class CppUberHybridIdea(Factorizer):
    name = "idea_cpp_uber_hybrid"
    description = "Native C++20 Multi-Core Race: Bitmask-Fermat + SQUFOF + AVX2 SIQS + 4-Way ILP Mont-Rho."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("uber", n)


class CppGodmodeIdea(Factorizer):
    name = "idea_cpp_godmode"
    description = "Zero-overhead adaptive router: instant SQUFOF/ILP-Rho <=52b, AVX2 SIQS + 16-stream ILP-Rho >=63b."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native("godmode", n)
