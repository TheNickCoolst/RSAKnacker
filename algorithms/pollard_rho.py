"""Pollard's Rho with Brent's cycle detection and a configurable GCD batch.

The batch size controls how many modular steps are combined into one
``math.gcd`` call. A larger batch needs fewer GCD calls but multiplies more
factors, so a batch that reaches ``n`` forces a step-by-step retry.

Measured locally on one machine with 6 random 56-bit balanced semiprimes
(Python 3.12, single run, only a rough orientation, not a guarantee):

    batch size   total time
    1            ~25.1 ms
    16           ~14.1 ms
    64           ~14.0 ms
    128          ~13.8 ms
    256          ~13.6 ms
    512          ~14.1 ms

Batch sizes from 16 to 512 are almost equal. ``DEFAULT_BATCH_SIZE = 128`` is
used as a balanced default and can be changed with
``PollardRhoFactorizer(batch_size=...)``.
"""

from __future__ import annotations

import math

from algorithms.base import Factorizer

DEFAULT_BATCH_SIZE = 128


def _brent_rho(n: int, batch_size: int) -> int | None:
    """Return a non-trivial factor of n using Brent-Rho with batched GCD."""
    for c in range(1, 64):
        y = 2
        r = 1
        q = 1
        g = 1
        x = y
        ys = y

        while g == 1:
            x = y
            for _ in range(r):
                y = (y * y + c) % n

            k = 0
            while k < r and g == 1:
                ys = y
                steps = min(batch_size, r - k)
                for _ in range(steps):
                    y = (y * y + c) % n
                    q = (q * abs(x - y)) % n
                g = math.gcd(q, n)
                k += steps
            r <<= 1

        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = math.gcd(abs(x - ys), n)

        if 1 < g < n:
            return g

    return None


class PollardRhoFactorizer(Factorizer):
    """Baseline Brent Pollard-Rho with batched GCD."""

    name = "pollard_rho"
    description = "Pollard's Rho with Brent's cycle detection and batched GCD."
    category = "baseline"

    def __init__(self, batch_size: int = DEFAULT_BATCH_SIZE) -> None:
        if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
            raise ValueError("batch_size must be an integer >= 1")
        self.batch_size = batch_size

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with Brent's variant of Pollard-Rho."""
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2
        if n % 3 == 0:
            return 3, n // 3

        root = math.isqrt(n)
        if root * root == n:
            return root, root

        g = _brent_rho(n, self.batch_size)
        if g is None:
            return None
        return g, n // g
