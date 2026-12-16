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
def test_algorithm_factors_32bit_semiprimes(algo_name: str) -> None:
    algo = ALGORITHMS[algo_name]
    rng = random.Random(999)
    # Use 28-bit balanced semiprimes so even Fermat finishes instantly in unit tests
    for _ in range(3):
        case = generate_semiprime(bits=28, rng=rng, profile="balanced")
        res = algo.factor(case.n)
        assert verify_factors(case.n, res), f"{algo_name} failed on n={case.n} (p={case.p}, q={case.q})"
