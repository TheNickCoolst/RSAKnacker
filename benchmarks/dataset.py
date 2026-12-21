"""Deterministic RSA test-case generation with an optional disk cache."""

from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable


PROFILES: dict[str, str] = {
    "balanced": "Two primes of about the same size.",
    "close_primes": "Two primes with a small gap (Fermat-friendly).",
    "smooth": "p - 1 is a product of small primes (p-1-friendly).",
    "unbalanced": "One small prime (about 1/3 of the bits) and one large prime.",
}


def _sieve_primes(limit: int) -> tuple[int, ...]:
    """Return all primes up to limit using a bytearray sieve."""
    if limit < 2:
        return ()
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for value in range(2, math.isqrt(limit) + 1):
        if sieve[value]:
            start = value * value
            sieve[start::value] = b"\x00" * (((limit - start) // value) + 1)
    return tuple(index for index, flag in enumerate(sieve) if flag)


_SIEVE_LIMIT = 1000
_SIEVE_PRIMES = _sieve_primes(_SIEVE_LIMIT)
# First 13 prime bases: deterministic for n < 3,317,044,064,679,887,385,961,981
# (about 3.3e24, far above 64-bit). For larger n this is a strong probable-prime test.
_MR_BASES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)


def is_probable_prime(n: int) -> bool:
    """Miller-Rabin primality test with a small-prime sieve.

    All primes up to 1000 reject composites before any modular exponentiation.
    Deterministic for n < 3,317,044,064,679,887,385,961,981 using the first 13
    prime bases in _MR_BASES. For larger integers (including > 64-bit) it is a
    strong probable-prime test with those bases.
    """
    if n < 2:
        return False
    for p in _SIEVE_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False
        if p * p > n:
            return True

    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1

    for a in _MR_BASES:
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _random_prime(bits: int, rng: random.Random) -> int:
    if bits < 2:
        raise ValueError("Prime bit size must be >= 2")
    while True:
        candidate = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if is_probable_prime(candidate):
            return candidate


def _next_prime(n: int) -> int:
    candidate = n | 1
    while not is_probable_prime(candidate):
        candidate += 2
    return candidate


@dataclass(frozen=True)
class BenchmarkCase:
    """Minimal benchmark input with bit size, profile, sample index and n."""

    bits: int
    profile: str
    sample_index: int
    n: int


@dataclass(frozen=True)
class RSACase(BenchmarkCase):
    """Benchmark input that also stores the RSA factors p and q."""

    p: int
    q: int


def generate_semiprime(bits: int, rng: random.Random, profile: str = "balanced") -> RSACase:
    """Generate a reproducible RSA semiprime N = p * q of exact bit length."""
    if bits < 16:
        raise ValueError("Bit size must be >= 16")

    half = bits // 2
    other = bits - half

    if profile == "balanced":
        while True:
            p = _random_prime(half, rng)
            q = _random_prime(other, rng)
            if p != q and (p * q).bit_length() == bits:
                return RSACase(bits=bits, profile=profile, sample_index=0, n=p * q, p=min(p, q), q=max(p, q))

    if profile == "close_primes":
        gap_bits = max(4, bits // 6)
        while True:
            p = _random_prime(half, rng)
            offset = rng.randrange(2, 1 << gap_bits, 2)
            q = _next_prime(p + offset)
            if p != q and (p * q).bit_length() == bits:
                return RSACase(bits=bits, profile=profile, sample_index=0, n=p * q, p=min(p, q), q=max(p, q))

    if profile == "smooth":
        # Construct p such that p - 1 is smooth (product of small primes)
        small = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]
        target_min = 1 << (half - 1)
        target_max = (1 << half) - 1
        while True:
            val = 2
            while val < target_min:
                val *= rng.choice(small)
            if val <= target_max and is_probable_prime(val + 1):
                p = val + 1
                q = _random_prime(other, rng)
                if p != q and (p * q).bit_length() == bits:
                    return RSACase(bits=bits, profile=profile, sample_index=0, n=p * q, p=min(p, q), q=max(p, q))

    if profile == "unbalanced":
        # One deliberately small factor (~1/3 of the bits) and one large factor.
        small_bits = max(2, bits // 3)
        large_bits = bits - small_bits
        while True:
            p = _random_prime(small_bits, rng)
            q = _random_prime(large_bits, rng)
            if p != q and (p * q).bit_length() == bits:
                return RSACase(bits=bits, profile=profile, sample_index=0, n=p * q, p=min(p, q), q=max(p, q))

    raise ValueError(f"Unknown profile '{profile}'. Use: {', '.join(PROFILES)}")


CACHE_VERSION = 1


def _suite_cache_key(bit_sizes: list[int], samples: int, profile: str, seed: int) -> str:
    """Return a stable cache key for the suite parameters."""
    payload = {
        "version": CACHE_VERSION,
        "bits": sorted(set(bit_sizes)),
        "samples": samples,
        "profile": profile,
        "seed": seed,
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def load_cached_suite(cache_dir: Path | str, key: str) -> list[RSACase] | None:
    """Load cached cases for key or return None if missing or invalid."""
    path = Path(cache_dir) / f"suite-{key}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("version") != CACHE_VERSION or data.get("key") != key:
        return None
    raw_cases = data.get("cases")
    if not isinstance(raw_cases, list):
        return None
    try:
        cases = [
            RSACase(
                bits=int(row["bits"]),
                profile=str(row["profile"]),
                sample_index=int(row["sample_index"]),
                n=int(row["n"]),
                p=int(row["p"]),
                q=int(row["q"]),
            )
            for row in raw_cases
        ]
    except (KeyError, TypeError, ValueError):
        return None
    if any(case.p * case.q != case.n for case in cases):
        return None
    return cases


def save_cached_suite(cache_dir: Path | str, key: str, cases: list[RSACase]) -> Path:
    """Write cases atomically to cache_dir and return the cache file path."""
    directory = Path(cache_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"suite-{key}.json"
    payload = {
        "version": CACHE_VERSION,
        "key": key,
        "cases": [
            {
                "bits": case.bits,
                "profile": case.profile,
                "sample_index": case.sample_index,
                "n": case.n,
                "p": case.p,
                "q": case.q,
            }
            for case in cases
        ],
    }
    temp = directory / f"suite-{key}.tmp"
    temp.write_text(json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    temp.replace(path)
    return path


def generate_suite(
    bit_sizes: list[int],
    samples: int = 3,
    profile: str = "balanced",
    seed: int = 42,
    cache_dir: Path | str | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> list[RSACase]:
    """Generate a deterministic suite of RSA test cases.

    Each (profile, bit size) pair uses the RNG seed f"{seed}:{profile}:{bits}",
    so a fixed seed, profile and bit size always reproduce the same cases.
    With ``cache_dir``, the suite is cached as JSON keyed by the sorted bit
    sizes, samples, profile, seed and cache version. A missing, corrupt or
    mismatched cache file is ignored and regenerated. ``progress(done, total)``
    is called after each newly generated case; it is not called on a cache hit.
    """
    if samples < 1:
        raise ValueError("samples must be >= 1")
    if not bit_sizes:
        raise ValueError("bit_sizes must not be empty")
    profiles = ["balanced", "close_primes", "smooth", "unbalanced"] if profile == "all" else [profile]
    cache_key = None
    if cache_dir is not None:
        cache_key = _suite_cache_key(bit_sizes, samples, profile, seed)
        cached = load_cached_suite(cache_dir, cache_key)
        if cached is not None:
            return cached

    cases: list[RSACase] = []
    total_cases = len(profiles) * len(bit_sizes) * samples
    for prof in profiles:
        for bits in bit_sizes:
            rng = random.Random(f"{seed}:{prof}:{bits}")
            for idx in range(samples):
                base_case = generate_semiprime(bits=bits, rng=rng, profile=prof)
                cases.append(
                    RSACase(
                        bits=base_case.bits,
                        profile=prof,
                        sample_index=idx + 1,
                        n=base_case.n,
                        p=base_case.p,
                        q=base_case.q,
                    )
                )
                if progress is not None:
                    progress(len(cases), total_cases)
    if cache_dir is not None and cache_key is not None:
        save_cached_suite(cache_dir, cache_key, cases)
    return cases
