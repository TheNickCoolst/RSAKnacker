from __future__ import annotations

import random
from collections.abc import Callable

import pytest

from benchmarks.dataset import RSACase, generate_semiprime


@pytest.fixture(autouse=True)
def _clean_runner_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep CI and local shell variables from changing runner tests."""
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.delenv("NO_COLOR", raising=False)


@pytest.fixture
def make_semiprime() -> Callable[..., RSACase]:
    """Factory for deterministic RSA semiprimes used across test modules."""

    def factory(bits: int = 32, profile: str = "balanced", seed: int = 42) -> RSACase:
        return generate_semiprime(bits=bits, rng=random.Random(seed), profile=profile)

    return factory


@pytest.fixture
def posix_timer():
    """Skip a test when the platform has no SIGALRM setitimer."""
    import signal

    if not hasattr(signal, "setitimer"):
        pytest.skip("POSIX timer required")
    return signal
