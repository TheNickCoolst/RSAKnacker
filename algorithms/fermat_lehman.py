from __future__ import annotations

import math

from algorithms.base import Factorizer


def _ceil_cuberoot(n: int) -> int:
    lo, hi = 0, 1 << ((n.bit_length() + 2) // 3)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid * mid * mid <= n:
            lo = mid
        else:
            hi = mid - 1
    return lo


class FermatLehmanIdea(Factorizer):
    """
    Lehman's factorization method: Fermat search with multipliers k.

    For k = 1..cbrt(n), compute a = ceil(sqrt(4kn)) and look for a square
    b^2 = a^2 - 4kn. A nontrivial gcd(a - b, n) or gcd(a + b, n) gives a factor.
    This extends Fermat's method to balanced semiprimes beyond close primes.
    """

    name = "idea_fermat_lehman"
    description = "Lehman's method: Fermat search with multipliers k up to cbrt(n)."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with Lehman's multiplier search."""
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2
        root = math.isqrt(n)
        if root * root == n:
            return root, root

        limit = _ceil_cuberoot(n)
        for k in range(1, limit + 1):
            target = 4 * k * n
            a = math.isqrt(target)
            if a * a < target:
                a += 1
            b2 = a * a - target
            b = math.isqrt(b2)
            if b * b != b2:
                continue
            for candidate in (a - b, a + b):
                g = math.gcd(candidate, n)
                if 1 < g < n:
                    return g, n // g
        return None
