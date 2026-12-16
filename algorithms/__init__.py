from __future__ import annotations

from algorithms.base import Factorizer
from algorithms.fermat import FermatFactorizer
from algorithms.pollard_p1 import PollardPMinusOneFactorizer
from algorithms.pollard_rho import PollardRhoFactorizer
from algorithms.quadratic_sieve import QuadraticSieveFactorizer
from algorithms.trial_division import TrialDivisionFactorizer

# Register all active baseline algorithms and custom ideas here.
ALGORITHMS: dict[str, Factorizer] = {
    "trial_division": TrialDivisionFactorizer(),
    "fermat": FermatFactorizer(),
    "pollard_rho": PollardRhoFactorizer(),
    "pollard_p1": PollardPMinusOneFactorizer(),
    "quadratic_sieve": QuadraticSieveFactorizer(),
}


def get_algorithms(selection: str = "all") -> list[Factorizer]:
    """Resolve a comma-separated list of algorithm names or 'all'."""
    if not selection or selection.strip().lower() == "all":
        return list(ALGORITHMS.values())

    selected: list[Factorizer] = []
    for raw_name in selection.split(","):
        name = raw_name.strip()
        if not name:
            continue
        if name not in ALGORITHMS:
            available = ", ".join(sorted(ALGORITHMS.keys()))
            raise ValueError(f"Unknown algorithm '{name}'. Available: {available}")
        selected.append(ALGORITHMS[name])
    return selected
