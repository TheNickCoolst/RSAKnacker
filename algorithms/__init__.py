from __future__ import annotations

import time as _time

_IMPORT_START = _time.perf_counter()

from algorithms.base import Factorizer
from algorithms.cpp_factorizers import (
    CppEcmIdea,
    CppHartIdea,
    CppIlpRhoIdea,
    CppMpqsIdea,
    CppParallelRhoIdea,
    CppPm1Idea,
    CppPollardRhoFactorizer,
    CppQuadraticSieveIdea,
    CppSiqsIdea,
    CppSqufofIdea,
    CppTrialDivisionIdea,
    CppUberHybridIdea,
)
from algorithms.ecm import ECMFactorizer
from algorithms.fermat import FermatFactorizer
from algorithms.fermat_lehman import FermatLehmanIdea
from algorithms.hybrid_idea_v1 import HybridPortfolioIdeaV1
from algorithms.pollard_p1 import PollardPMinusOneFactorizer
from algorithms.pollard_rho import PollardRhoFactorizer
from algorithms.quadratic_sieve import QuadraticSieveFactorizer
from algorithms.trial_division import TrialDivisionFactorizer
from algorithms.williams_p_plus_1 import WilliamsPPlusOneFactorizer

# Register all active baseline algorithms and custom ideas here.
ALGORITHMS: dict[str, Factorizer] = {
    "trial_division": TrialDivisionFactorizer(),
    "fermat": FermatFactorizer(),
    "idea_fermat_lehman": FermatLehmanIdea(),
    "pollard_rho": PollardRhoFactorizer(),
    "pollard_p1": PollardPMinusOneFactorizer(),
    "williams_p1": WilliamsPPlusOneFactorizer(),
    "ecm": ECMFactorizer(),
    "quadratic_sieve": QuadraticSieveFactorizer(),
    "cpp_pollard_rho": CppPollardRhoFactorizer(),
    "idea_hybrid_v1": HybridPortfolioIdeaV1(),
    "idea_cpp_trial_division": CppTrialDivisionIdea(),
    "idea_cpp_parallel_rho": CppParallelRhoIdea(),
    "idea_cpp_ilp_rho": CppIlpRhoIdea(),
    "idea_cpp_squfof": CppSqufofIdea(),
    "idea_cpp_hart": CppHartIdea(),
    "idea_cpp_pm1": CppPm1Idea(),
    "idea_cpp_ecm": CppEcmIdea(),
    "idea_cpp_qs": CppQuadraticSieveIdea(),
    "idea_cpp_mpqs": CppMpqsIdea(),
    "idea_cpp_siqs": CppSiqsIdea(),
    "idea_cpp_uber_hybrid": CppUberHybridIdea(),
}

IMPORT_TIME_SEC = _time.perf_counter() - _IMPORT_START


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
