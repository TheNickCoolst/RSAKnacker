"""Williams' p+1 using multiple Lucas seeds.

Known failure causes (returns ``None``):
- Both factors' Lucas ranks divide the same smooth exponent ``M``. A seed
  chooses the rank per prime factor through the Legendre symbol of
  ``D = seed^2 - 4``: a non-residue uses ``p + 1``, a residue uses
  ``p - 1``. If both ranks are smooth under the current bound, then
  ``V_M = 2 (mod n)`` and ``gcd(V_M - 2, n) = n``. The partial check every
  32 primes (``idx % 32 == 0``) only separates them at those checkpoints.
  Example: ``101 * 103`` fails with every seed because both ``p + 1 = 102``
  and ``q + 1 = 104`` are smooth, and the residue seeds fall back to smooth
  ``p - 1`` / ``q - 1`` as well.
- Neither the relevant ``p + 1`` nor ``p - 1`` is smooth under the largest
  bound ``60000``.
- Only 6 fixed seeds are tried; no backtracking happens when ``gcd == n``.

Bounds: ``2000, 15000, 60000``; seeds: ``3, 5, 7, 11, 13, 17``.
"""

from __future__ import annotations

import math

from algorithms.base import Factorizer


def _small_primes(limit: int) -> list[int]:
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(limit) + 1):
        if sieve[p]:
            sieve[p * p : limit + 1 : p] = b"\x00" * ((limit - p * p) // p + 1)
    return [i for i, is_p in enumerate(sieve) if is_p]


def _lucas_v(k: int, p_val: int, n: int) -> int:
    """Compute V_k(p_val, 1) mod n using binary Lucas chain."""
    v0 = 2
    v1 = p_val % n
    for bit in bin(k)[2:]:
        if bit == "1":
            v0 = (v0 * v1 - p_val) % n
            v1 = (v1 * v1 - 2) % n
        else:
            v1 = (v0 * v1 - p_val) % n
            v0 = (v0 * v0 - 2) % n
    return v0


SEED_VALUES = (3, 5, 7, 11, 13, 17)
BOUNDS = (2_000, 15_000, 60_000)
# Backwards-compatible private aliases.
_SEED_VALUES = SEED_VALUES
_BOUNDS = BOUNDS


def _williams_stage(n: int, seed: int, bound: int, primes: list[int]) -> int | None:
    v = seed % n
    for idx, p in enumerate(primes):
        pk = p
        while pk * p <= bound:
            pk *= p
        v = _lucas_v(pk, v, n)
        if idx % 32 == 0:
            g = math.gcd(v - 2, n)
            if 1 < g < n:
                return g
            if g == n:
                return None
    g = math.gcd(v - 2, n)
    return g if 1 < g < n else None


class WilliamsPPlusOneFactorizer(Factorizer):
    """Baseline Williams p+1 factorization with multiple Lucas seeds."""

    name = "williams_p1"
    description = "Williams' p+1 factorization using multiple Lucas seeds (exploits smooth p+1)."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with Williams' p+1 method across bounds and seeds."""
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2

        for bound in _BOUNDS:
            primes = _small_primes(bound)
            for seed in _SEED_VALUES:
                common = math.gcd(seed, n)
                if 1 < common < n:
                    return common, n // common
                g = _williams_stage(n, seed, bound, primes)
                if g is not None:
                    return g, n // g
        return None
