from __future__ import annotations

import math

from algorithms.base import Factorizer


class TrialDivisionFactorizer(Factorizer):
    name = "trial_division"
    description = "Optimized 6k ± 1 trial division up to sqrt(n)."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2
        if n % 3 == 0:
            return 3, n // 3

        limit = math.isqrt(n)
        d = 5
        while d <= limit:
            if n % d == 0:
                return d, n // d
            if n % (d + 2) == 0:
                return d + 2, n // (d + 2)
            d += 6
        return None
