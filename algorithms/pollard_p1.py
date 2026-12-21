"""Pollard's p-1 with multiple bases.

Known failure causes (returns ``None``):
- Both ``p - 1`` and ``q - 1`` are B-smooth for the same bound. Then
  ``a^M = 1 (mod n)`` for every base coprime to n and ``gcd(a - 1, n) = n``.
  The partial check every 64 primes (``idx % 64 == 0``) only separates the
  factors if one side becomes 1 at one of those checkpoints. Example:
  ``101 * 103`` fails with all bases because ``p - 1 = 2^2 * 5^2`` and
  ``q - 1 = 2 * 3 * 17`` are both smooth under the first bound.
- Neither ``p - 1`` nor ``q - 1`` is smooth under the largest bound
  ``500000`` (the stage ends with ``gcd = 1``).
- One factor is smooth only under a smaller bound but the partial GCD
  already reached ``n`` for every base; the method has no backtracking.

Bounds: ``2000, 20000, 100000, 500000``; bases: ``2, 3, 5, 7, 11``.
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


BASES = (2, 3, 5, 7, 11)
BOUNDS = (2_000, 20_000, 100_000, 500_000)
# Backwards-compatible private aliases.
_BASES = BASES
_BOUNDS = BOUNDS


def _p1_stage(n: int, base: int, bound: int, primes: list[int]) -> int | None:
    a = base % n
    for idx, p in enumerate(primes):
        # Raise a to p^k where p^k <= bound.
        pk = p
        while pk * p <= bound:
            pk *= p
        a = pow(a, pk, n)
        if idx % 64 == 0:
            g = math.gcd(a - 1, n)
            if 1 < g < n:
                return g
            if g == n:
                return None
    g = math.gcd(a - 1, n)
    return g if 1 < g < n else None


class PollardPMinusOneFactorizer(Factorizer):
    """Baseline Pollard p-1 method with multiple bases and smoothness bounds."""

    name = "pollard_p1"
    description = "Pollard's p-1 method with multiple bases (exploits smooth p-1 factors)."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with Pollard's p-1 method across bounds and bases."""
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2

        for bound in _BOUNDS:
            primes = _small_primes(bound)
            for base in _BASES:
                common = math.gcd(base, n)
                if 1 < common < n:
                    return common, n // common
                g = _p1_stage(n, base, bound, primes)
                if g is not None:
                    return g, n // g
        return None
