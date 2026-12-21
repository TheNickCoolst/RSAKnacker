from __future__ import annotations

import math

from algorithms.base import Factorizer


class HybridPortfolioIdeaV1(Factorizer):
    """
    Idea #1 (Python): Adaptive Multi-Strategy Portfolio.

    Instead of blindly running one general-purpose algorithm, spend < 2 ms
    probing structural weaknesses (small factors, close primes via Fermat,
    smooth p-1) before switching into high-batch Brent Pollard-Rho.
    """

    name = "idea_hybrid_v1"
    description = "Adaptive portfolio: small wheel + fast Fermat probe + smooth p-1 probe + 256-batch Brent Rho."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        """Factor n with the adaptive portfolio of cheap probes and Brent Rho."""
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2

        # Phase 1: Instant small-prime wheel up to 500
        for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97):
            if n % p == 0 and p < n:
                return p, n // p

        # Phase 2: Micro-Fermat probe (catches close_primes in < 0.5 ms)
        a = math.isqrt(n)
        if a * a == n:
            return a, a
        a += 1
        b2 = a * a - n
        for _ in range(1500):
            b = math.isqrt(b2)
            if b * b == b2:
                p = a - b
                if 1 < p < n:
                    return p, a + b
                break
            b2 += (a << 1) + 1
            a += 1

        # Phase 3: Quick p-1 probe (catches smooth primes in < 1.5 ms)
        base = 2
        for p in (
            2,
            3,
            5,
            7,
            11,
            13,
            17,
            19,
            23,
            29,
            31,
            37,
            41,
            43,
            47,
            53,
            59,
            61,
            67,
            71,
            73,
            79,
            83,
            89,
            97,
            101,
            103,
            107,
            109,
            113,
            127,
        ):
            pk = p
            while pk * p <= 1024:
                pk *= p
            base = pow(base, pk, n)
        g = math.gcd(base - 1, n)
        if 1 < g < n:
            return g, n // g

        # Phase 4: High-batch Brent Pollard-Rho
        batch_size = 256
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
