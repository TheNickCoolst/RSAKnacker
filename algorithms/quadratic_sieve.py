from __future__ import annotations

import math

from algorithms.base import Factorizer


def _sieve_primes(limit: int) -> list[int]:
    if limit < 2:
        return []
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(limit) + 1):
        if sieve[p]:
            sieve[p * p : limit + 1 : p] = b"\x00" * ((limit - p * p) // p + 1)
    return [i for i, is_p in enumerate(sieve) if is_p]


def _tonelli_shanks(n: int, p: int) -> int | None:
    """Compute r such that r^2 == n (mod p) for odd prime p, or None if non-residue."""
    n %= p
    if n == 0:
        return 0
    if pow(n, (p - 1) // 2, p) != 1:
        return None
    if p % 4 == 3:
        return pow(n, (p + 1) // 4, p)

    q = p - 1
    s = 0
    while q % 2 == 0:
        q //= 2
        s += 1

    z = 2
    while pow(z, (p - 1) // 2, p) != p - 1:
        z += 1

    m = s
    c = pow(z, q, p)
    t = pow(n, q, p)
    r = pow(n, (q + 1) // 2, p)

    while t != 1:
        i = 1
        t2 = (t * t) % p
        while t2 != 1:
            t2 = (t2 * t2) % p
            i += 1
        b = pow(c, 1 << (m - i - 1), p)
        m = i
        c = (b * b) % p
        t = (t * c) % p
        r = (r * b) % p
    return r


class QuadraticSieveFactorizer(Factorizer):
    name = "quadratic_sieve"
    description = "Sub-exponential Quadratic Sieve with Tonelli-Shanks & GF(2) bitmask elimination."
    category = "baseline"

    def factor(self, n: int) -> tuple[int, int] | None:
        if n <= 3:
            return None
        if n % 2 == 0:
            return 2, n // 2

        root = math.isqrt(n)
        if root * root == n:
            return root, root

        # Choose factor base bound B heuristically from bit size
        ln_n = math.log(n)
        ln_ln_n = max(1.0, math.log(max(ln_n, 2.0)))
        L = math.exp(math.sqrt(ln_n * ln_ln_n))
        bound = max(60, int((L ** (1.0 / math.sqrt(2.0))) * 0.75))

        primes = _sieve_primes(bound)
        factor_base: list[int] = []
        roots: list[tuple[int, ...]] = []
        log_primes: list[float] = []

        for p in primes:
            if n % p == 0 and 1 < p < n:
                return p, n // p
            if p == 2:
                factor_base.append(2)
                roots.append((1,))
                log_primes.append(1.0)
            else:
                r = _tonelli_shanks(n, p)
                if r is not None:
                    factor_base.append(p)
                    roots.append((r, p - r) if r != 0 else (0,))
                    log_primes.append(math.log2(p))

        fb_len = len(factor_base)
        if fb_len == 0:
            return None

        # Incremental GF(2) elimination state
        pivots: dict[int, tuple[int, int]] = {}
        relations_x: list[int] = []
        relations_exp: list[list[tuple[int, int]]] = []

        block_size = max(2048, min(65536, bound * 8))
        tolerance = max(12.0, math.log2(bound) * 1.6)
        start = 1

        while True:
            sieve = [0.0] * block_size
            for p, p_roots, lp in zip(factor_base, roots, log_primes):
                for r in p_roots:
                    offset = (r - (root + start)) % p
                    for idx in range(offset, block_size, p):
                        sieve[idx] += lp

            mid_val = (root + start + block_size // 2) ** 2 - n
            threshold = math.log2(max(mid_val, 2)) - tolerance

            for idx, score in enumerate(sieve):
                if score < threshold:
                    continue

                x_val = root + start + idx
                q_val = x_val * x_val - n
                if q_val <= 0:
                    continue

                rem = q_val
                exps: list[tuple[int, int]] = []
                parity_mask = 0

                for j, p in enumerate(factor_base):
                    if rem % p == 0:
                        cnt = 0
                        while rem % p == 0:
                            rem //= p
                            cnt += 1
                        exps.append((j, cnt))
                        if cnt & 1:
                            parity_mask |= 1 << j
                        if rem == 1:
                            break

                if rem != 1:
                    continue

                rel_idx = len(relations_x)
                relations_x.append(x_val % n)
                relations_exp.append(exps)

                pm = parity_mask
                cm = 1 << rel_idx

                while pm:
                    msb = pm.bit_length() - 1
                    if msb in pivots:
                        p_pm, p_cm = pivots[msb]
                        pm ^= p_pm
                        cm ^= p_cm
                    else:
                        pivots[msb] = (pm, cm)
                        break

                if pm == 0:
                    # Found linear dependency -> try extracting factor
                    factor = self._extract_factor(n, factor_base, relations_x, relations_exp, cm)
                    if factor is not None:
                        return factor

            start += block_size
            if start > block_size * 500:
                return None

    @staticmethod
    def _extract_factor(
        n: int,
        factor_base: list[int],
        relations_x: list[int],
        relations_exp: list[list[tuple[int, int]]],
        comb_mask: int,
    ) -> tuple[int, int] | None:
        x_prod = 1
        total_exp: dict[int, int] = {}

        idx = 0
        mask = comb_mask
        while mask:
            if mask & 1:
                x_prod = (x_prod * relations_x[idx]) % n
                for fb_idx, cnt in relations_exp[idx]:
                    total_exp[fb_idx] = total_exp.get(fb_idx, 0) + cnt
            mask >>= 1
            idx += 1

        y_prod = 1
        for fb_idx, cnt in total_exp.items():
            y_prod = (y_prod * pow(factor_base[fb_idx], cnt // 2, n)) % n

        for candidate in (abs(x_prod - y_prod), x_prod + y_prod):
            g = math.gcd(candidate, n)
            if 1 < g < n:
                return g, n // g
        return None
