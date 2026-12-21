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


_SEED_VALUES = (3, 5, 7, 11, 13, 17)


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
    name = "williams_p1"
    description = "Williams' p+1 factorization using multiple Lucas seeds (exploits smooth p+1)."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2

        for bound in (2_000, 15_000, 60_000):
            primes = _small_primes(bound)
            for seed in _SEED_VALUES:
                common = math.gcd(seed, n)
                if 1 < common < n:
                    return common, n // common
                g = _williams_stage(n, seed, bound, primes)
                if g is not None:
                    return g, n // g
        return None
