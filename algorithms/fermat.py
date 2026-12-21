from __future__ import annotations

import math

from algorithms.base import Factorizer


class FermatFactorizer(Factorizer):
    """Baseline Fermat factorization for close prime factors."""

    name = "fermat"
    description = "Fermat's factorization method (very fast when p and q are close)."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n by searching for a square difference near sqrt(n)."""
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2

        a = math.isqrt(n)
        if a * a == n:
            return a, a
        a += 1

        b2 = a * a - n
        while True:
            b = math.isqrt(b2)
            if b * b == b2:
                p = a - b
                q = a + b
                if 1 < p < n:
                    return p, q
                return None
            # (a + 1)^2 - a^2 = 2a + 1
            b2 += (a << 1) + 1
            a += 1
            if a > (n + 1) // 2:
                return None
