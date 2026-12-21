from __future__ import annotations

from abc import ABC, abstractmethod


class Factorizer(ABC):
    """Base interface for all RSA factorization baselines and custom ideas."""

    name: str = "base"
    description: str = ""
    category: str = "baseline"  # "baseline" or "idea"

    @abstractmethod
    def factor(self, n: int) -> tuple[int, int] | None:
        """Return a non-trivial factor pair (p, q) with p * q == n, or None."""
        raise NotImplementedError


def verify_factors(n: int, result: object) -> bool:
    """Verify that result is a valid non-trivial factorization of n."""
    if not isinstance(result, (list, tuple)) or len(result) != 2:
        return False
    p, q = result
    if not isinstance(p, int) or not isinstance(q, int):
        return False
    return 1 < p < n and 1 < q < n and p * q == n
