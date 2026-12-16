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


def _run_native(parallel: bool, n: int) -> tuple[int, int] | None:
    if n.bit_length() >= 126:
        return None

    lib = _load_shared_lib()
    if lib is not None:
        out_buf = ctypes.create_string_buffer(128)
        ok = lib.factor_cstr(str(n).encode("ascii"), 1 if parallel else 0, 0, out_buf, 128)
        if ok:
            p = int(out_buf.value.decode("ascii"))
            if 1 < p < n and n % p == 0:
                return p, n // p
        return None

    # Fallback to CLI binary if shared library loading failed
    if _BIN_PATH.exists():
        mode = "parallel" if parallel else "rho"
        proc = subprocess.run([str(_BIN_PATH), mode, str(n)], capture_output=True, text=True, check=False)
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
        return _run_native(parallel=False, n=n)


class CppParallelRhoIdea(Factorizer):
    name = "idea_cpp_parallel_rho"
    description = "Native C++20 Multi-Core Montgomery Pollard-Rho + Binary GCD + Fermat probe (ctypes)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        return _run_native(parallel=True, n=n)
