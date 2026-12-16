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


class PollardPMinusOneFactorizer(Factorizer):
    name = "pollard_p1"
    description = "Pollard's p-1 method (exploits smooth p-1 factors)."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2

        for bound in (2_000, 20_000, 100_000, 500_000):
            a = 2
            primes = _small_primes(bound)
            for idx, p in enumerate(primes):
                # Raise a to p^k where p^k <= bound
                pk = p
                while pk * p <= bound:
                    pk *= p
                a = pow(a, pk, n)
                if idx % 64 == 0:
                    g = math.gcd(a - 1, n)
                    if 1 < g < n:
                        return g, n // g
                    if g == n:
                        break
            g = math.gcd(a - 1, n)
            if 1 < g < n:
                return g, n // g
        return None
