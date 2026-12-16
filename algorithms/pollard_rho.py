from __future__ import annotations

import math

from algorithms.base import Factorizer


class PollardRhoFactorizer(Factorizer):
    name = "pollard_rho"
    description = "Pollard's Rho with Brent's cycle detection and batched GCD."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2
        if n % 3 == 0:
            return 3, n // 3

        root = math.isqrt(n)
        if root * root == n:
            return root, root

        batch_size = 128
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
                return g, n // g

        return None
