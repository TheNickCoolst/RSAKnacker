"""Trial division with a wheel over the primorial 2*3*5*7*11*13*17."""

from __future__ import annotations

import math

from algorithms.base import Factorizer

# Coprime residues of the primorial 2*3*5*7*11*13*17 = 510510.
# Only candidates 19, 23, 29, ... are tested, so 18.1% of all numbers
# instead of 33.3% for a 6k +- 1 loop.
WHEEL_PRIMES = (2, 3, 5, 7, 11, 13, 17)
WHEEL_SIZE = 510510  # 2*3*5*7*11*13*17
WHEEL_MODULUS = WHEEL_SIZE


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
    steps = tuple(b - a for a, b in zip(candidates, candidates[1:]))
    wrap = modulus + first - candidates[-1]
    return first, steps + (wrap,), modulus


_WHEEL_FIRST, _WHEEL_STEPS, _WHEEL_MODULUS = _build_wheel(WHEEL_PRIMES)


class TrialDivisionFactorizer(Factorizer):
    name = "trial_division"
    description = "Wheel-510510 trial division up to sqrt(n)."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        if n <= 3:
            return None
        for p in WHEEL_PRIMES:
            if n % p == 0:
                return (p, n // p) if p < n else None

        limit = math.isqrt(n)
        d = _WHEEL_FIRST
        if d <= limit and n % d == 0:
            return d, n // d
        steps = _WHEEL_STEPS
        modulus = _WHEEL_MODULUS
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
