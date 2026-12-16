from __future__ import annotations

import random

import pytest

from algorithms import ALGORITHMS
from algorithms.base import verify_factors
from benchmarks.dataset import generate_semiprime


@pytest.mark.parametrize("profile", ["balanced", "close_primes", "smooth"])
def test_dataset_generation(profile: str) -> None:
    rng = random.Random(123)
    case = generate_semiprime(bits=32, rng=rng, profile=profile)
    assert case.n == case.p * case.q
    assert case.n.bit_length() == 32
    assert case.p != case.q


@pytest.mark.parametrize("algo_name", sorted(ALGORITHMS.keys()))
def test_algorithm_factors_28bit_semiprimes(algo_name: str) -> None:
    algo = ALGORITHMS[algo_name]
    rng = random.Random(999)
    for _ in range(3):
        case = generate_semiprime(bits=28, rng=rng, profile="balanced")
        res = algo.factor(case.n)
        assert verify_factors(case.n, res), f"{algo_name} failed on n={case.n} (p={case.p}, q={case.q})"


@pytest.mark.parametrize("algo_name", ["idea_cpp_siqs", "idea_cpp_mpqs", "idea_cpp_uber_hybrid"])
def test_native_sieve_engines_48bit(algo_name: str) -> None:
    algo = ALGORITHMS[algo_name]
    rng = random.Random(42)
    case = generate_semiprime(bits=48, rng=rng, profile="balanced")
    res = algo.factor(case.n)
    assert verify_factors(case.n, res), f"{algo_name} failed on 48-bit n={case.n}"


def test_mont256_cracks_144bit_smooth_rsa() -> None:
    """Verify the zero-dependency 256-bit CIOS Montgomery engine on >128-bit RSA."""
    rng = random.Random(777)
    case = generate_semiprime(bits=144, rng=rng, profile="smooth")
    res = ALGORITHMS["idea_cpp_pm1"].factor(case.n)
    assert verify_factors(case.n, res), f"Mont256 p-1 failed on 144-bit smooth n={case.n}"
