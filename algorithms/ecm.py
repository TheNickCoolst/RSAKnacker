"""Python ECM baseline with Stage 1 and Stage 2.

Iteration and time limits (deterministic, no wall-clock limit inside factor()):
- Stage 1 bound B1: 500 (bits <= 40), 2,500 (bits <= 56), 10,000 (above).
- Stage 2 bound B2: 10 * B1. Stage 2 tests primes B1 < q <= B2 on the
  Stage 1 point using one Montgomery ladder per prime.
- Maximum curves per factor() call: 64.
- Standard benchmark timeouts are enforced externally by the runner's worker.
"""

from __future__ import annotations

import math
import random

from algorithms.base import Factorizer
from benchmarks.dataset import is_probable_prime

STAGE2_FACTOR = 10


def _small_primes(limit: int) -> list[int]:
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(limit) + 1):
        if sieve[p]:
            sieve[p * p : limit + 1 : p] = b"\x00" * ((limit - p * p) // p + 1)
    return [i for i, is_p in enumerate(sieve) if is_p]


def _x_dbl(x: int, z: int, a24: int, n: int) -> tuple[int, int]:
    u = (x + z) % n
    u = (u * u) % n
    v = (x - z) % n
    v = (v * v) % n
    diff = (u - v) % n
    x2 = (u * v) % n
    z2 = (diff * (v + a24 * diff)) % n
    return x2, z2


def _x_add(xp: int, zp: int, xq: int, zq: int, xdiff: int, zdiff: int, n: int) -> tuple[int, int]:
    u = ((xp - zp) * (xq + zq)) % n
    v = ((xp + zp) * (xq - zq)) % n
    s = (u + v) % n
    d = (u - v) % n
    x_sum = (zdiff * s * s) % n
    z_sum = (xdiff * d * d) % n
    return x_sum, z_sum


def _montgomery_ladder(k: int, x1: int, z1: int, a24: int, n: int) -> tuple[int, int]:
    x0, z0 = x1, z1
    x2, z2 = _x_dbl(x1, z1, a24, n)
    for bit in bin(k)[3:]:
        if bit == "1":
            x0, z0 = _x_add(x0, z0, x2, z2, x1, z1, n)
            x2, z2 = _x_dbl(x2, z2, a24, n)
        else:
            x2, z2 = _x_add(x0, z0, x2, z2, x1, z1, n)
            x0, z0 = _x_dbl(x0, z0, a24, n)
    return x0, z0


def _ecm_stage2(n: int, x: int, z: int, a24: int, stage2_primes: list[int]) -> int | None:
    product = 1
    for idx, prime in enumerate(stage2_primes):
        _, zq = _montgomery_ladder(prime, x, z, a24, n)
        if zq == 0:
            continue
        product = (product * zq) % n
        if idx % 16 == 0:
            g = math.gcd(product, n)
            if 1 < g < n:
                return g
            if g == n:
                return None
    g = math.gcd(product, n)
    return g if 1 < g < n else None


class ECMFactorizer(Factorizer):
    """Baseline Lenstra ECM with Montgomery x-only coordinates (stages 1+2)."""

    name = "ecm"
    description = "Lenstra's Elliptic Curve Method (Montgomery x-only coordinates, Stages 1+2)."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with Lenstra's elliptic curve method."""
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2

        root = math.isqrt(n)
        if root * root == n:
            return root, root
        if is_probable_prime(n):
            return None

        bits = n.bit_length()
        b1 = 500 if bits <= 40 else (2_500 if bits <= 56 else 10_000)
        b2 = b1 * STAGE2_FACTOR
        primes = _small_primes(b1)
        prime_powers: list[int] = []
        for p in primes:
            pk = p
            while pk * p <= b1:
                pk *= p
            prime_powers.append(pk)
        stage2_primes = [p for p in _small_primes(b2) if p > b1]

        rng = random.Random(1337)
        for _curve in range(64):
            x = rng.randrange(2, n - 1)
            z = 1
            a24 = rng.randrange(2, n - 1)
            stage1_ok = True
            for idx, pk in enumerate(prime_powers):
                x, z = _montgomery_ladder(pk, x, z, a24, n)
                if idx % 16 == 0:
                    g = math.gcd(z, n)
                    if 1 < g < n:
                        return g, n // g
                    if g == n:
                        stage1_ok = False
                        break
            if stage1_ok:
                g = math.gcd(z, n)
                if 1 < g < n:
                    return g, n // g
            else:
                continue
            stage2_factor = _ecm_stage2(n, x, z, a24, stage2_primes)
            if stage2_factor is not None:
                return stage2_factor, n // stage2_factor
        return None
