"""Trial division with a wheel over the primorial 2*3*5*7*11*13*17.

Default wheel: 510510 (primes up to 17). The wheel can be changed per instance
with ``TrialDivisionFactorizer(wheel_primes=...)``.

Measured wheel comparison (local single run, rough orientation only):

    wheel     modulus   candidates   build time   step table
    2310      2310      207,359      0.09 ms      479 steps
    510510    510510    180,522      16.1 ms      92,159 steps
    9699690   9699690   171,020      620.6 ms     1,658,879 steps

Candidate count is for candidates tested below 1,000,000.

Decision: keep 510510 as the default. The 9699690 wheel saves only about
5.3% of the modular checks compared with 510510, but its start cost is about
38x larger and its table has about 18x more entries. Against 2310 the 9699690
wheel saves about 17.5% of the checks, but it builds about 6900x slower.
2310 is a good option when start time matters more than the last few percent
of candidate checks. 9699690 is not worth the start cost for this benchmark.
"""

from __future__ import annotations

import math
from itertools import pairwise

from algorithms.base import Factorizer

# Coprime residues of the primorial 2*3*5*7*11*13*17 = 510510.
# Only candidates 19, 23, 29, ... are tested, so 18.1% of all numbers
# instead of 33.3% for a 6k +- 1 loop.
WHEEL_PRIMES_2310 = (2, 3, 5, 7, 11)
WHEEL_PRIMES_510510 = (2, 3, 5, 7, 11, 13, 17)
WHEEL_PRIMES_9699690 = (2, 3, 5, 7, 11, 13, 17, 19)
WHEEL_PRIMES = WHEEL_PRIMES_510510
WHEEL_SIZE = 510510  # 2*3*5*7*11*13*17


def _build_wheel(primes: tuple[int, ...]) -> tuple[int, tuple[int, ...], int]:
    if not primes:
        return 2, (1,), 1
    modulus = 1
    residues = [1]
    for p in primes:
        expanded: list[int] = []
        for r in residues:
            for k in range(p):
                value = r + k * modulus
                if value % p != 0:
                    expanded.append(value)
        residues = expanded
        modulus *= p
    residues.sort()
    candidates = [r for r in residues if r > 1]
    first = candidates[0]
    steps = tuple(b - a for a, b in pairwise(candidates))
    wrap = modulus + first - candidates[-1]
    return first, (*steps, wrap), modulus


_WHEEL_FIRST, _WHEEL_STEPS, _WHEEL_MODULUS = _build_wheel(WHEEL_PRIMES)


class TrialDivisionFactorizer(Factorizer):
    """Baseline trial division using a primorial wheel and step table."""

    name = "trial_division"
    description = "Wheel-510510 trial division up to sqrt(n)."
    category = "baseline"

    def __init__(self, wheel_primes: tuple[int, ...] = WHEEL_PRIMES) -> None:
        if not wheel_primes:
            raise ValueError("wheel_primes must not be empty")
        self.wheel_primes = tuple(wheel_primes)
        if self.wheel_primes == WHEEL_PRIMES:
            self._first, self._steps, self._modulus = _WHEEL_FIRST, _WHEEL_STEPS, _WHEEL_MODULUS
        else:
            self._first, self._steps, self._modulus = _build_wheel(self.wheel_primes)

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n by trial division with the configured wheel."""
        if n <= 3:
            return None
        for p in self.wheel_primes:
            if n % p == 0:
                return (p, n // p) if p < n else None

        limit = math.isqrt(n)
        d = self._first
        if d <= limit and n % d == 0:
            return d, n // d
        steps = self._steps
        modulus = self._modulus
        # Complete wheel blocks below the limit need no bound check in the hot loop.
        while d + modulus <= limit:
            for step in steps:
                d += step
                if n % d == 0:
                    return d, n // d
        # At most one partial block remains: test candidates with an explicit limit check.
        while True:
            for step in steps:
                d += step
                if d > limit:
                    return None
                if n % d == 0:
                    return d, n // d
