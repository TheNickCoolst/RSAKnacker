from __future__ import annotations

import math
import random

from algorithms.base import Factorizer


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


class ECMFactorizer(Factorizer):
    name = "ecm"
    description = "Lenstra's Elliptic Curve Method (Montgomery x-only coordinates, Stage 1)."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2

        root = math.isqrt(n)
        if root * root == n:
            return root, root

        bits = n.bit_length()
        b1 = 500 if bits <= 40 else (2_500 if bits <= 56 else 10_000)
        primes = _small_primes(b1)
        prime_powers: list[int] = []
        for p in primes:
            pk = p
            while pk * p <= b1:
                pk *= p
            prime_powers.append(pk)

        rng = random.Random(1337)
        for _curve in range(64):
            x = rng.randrange(2, n - 1)
            z = 1
            a24 = rng.randrange(2, n - 1)

            for idx, pk in enumerate(prime_powers):
                x, z = _montgomery_ladder(pk, x, z, a24, n)
                if idx % 16 == 0:
                    g = math.gcd(z, n)
                    if 1 < g < n:
                        return g, n // g
                    if g == n:
                        break
            g = math.gcd(z, n)
            if 1 < g < n:
                return g, n // g
        return None
