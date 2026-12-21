from __future__ import annotations

import random

import pytest

from algorithms import ALGORITHMS, get_algorithms
from algorithms.base import verify_factors
from benchmarks.dataset import generate_semiprime, generate_suite, is_probable_prime
from benchmarks.runner import (
    CaseResult,
    _fit_log2_linear,
    _format_duration,
    _format_extrapolated_log2,
    build_markdown_report,
)


def test_verify_factors_rejects_bad_values() -> None:
    n = 15
    for bad in [
        None,
        (1, 15),
        (15, 1),
        (3, 6),
        (3, 5, 1),
        (3.0, 5),
        ("3", "5"),
        (0, 15),
        (-3, -5),
        (n, 1),
    ]:
        assert verify_factors(n, bad) is False, bad
    assert verify_factors(n, (3, 5)) is True
    assert verify_factors(n, (5, 3)) is True


@pytest.mark.parametrize("profile", ["balanced", "close_primes", "smooth", "unbalanced"])
def test_generated_semiprimes_are_valid(profile: str) -> None:
    rng = random.Random(f"prop:{profile}")
    for bits in (16, 20, 24, 28):
        for _ in range(5):
            case = generate_semiprime(bits=bits, rng=rng, profile=profile)
            assert case.n == case.p * case.q
            assert case.p < case.q
            assert case.n.bit_length() == bits
            assert is_probable_prime(case.p) and is_probable_prime(case.q)


def test_unknown_profile_raises() -> None:
    with pytest.raises(ValueError):
        generate_semiprime(bits=24, rng=random.Random(1), profile="nope")


@pytest.mark.parametrize("algo_name", sorted(ALGORITHMS))
def test_algorithm_result_contract_on_random_semiprimes(algo_name: str) -> None:
    """Every algorithm must either return None or a verified factor pair. Never a wrong pair."""
    algo = ALGORITHMS[algo_name]
    rng = random.Random(f"algo:{algo_name}")
    for profile in ("balanced", "close_primes", "smooth", "unbalanced"):
        for _ in range(3):
            case = generate_semiprime(bits=20, rng=rng, profile=profile)
            res = algo.factor(case.n)
            assert res is None or verify_factors(case.n, res), (
                f"{algo_name} returned an invalid pair on {profile} n={case.n}: {res!r}"
            )


def test_trial_division_always_factors_random_semiprimes() -> None:
    algo = ALGORITHMS["trial_division"]
    rng = random.Random("trial-division")
    for profile in ("balanced", "close_primes", "smooth", "unbalanced"):
        for _ in range(5):
            case = generate_semiprime(bits=20, rng=rng, profile=profile)
            res = algo.factor(case.n)
            assert verify_factors(case.n, res), f"trial_division failed on {profile} n={case.n}"


def test_get_algorithms_selection() -> None:
    assert [a.name for a in get_algorithms("all")] == list(ALGORITHMS.keys())
    assert [a.name for a in get_algorithms(" fermat , trial_division ")] == ["fermat", "trial_division"]
    with pytest.raises(ValueError):
        get_algorithms("does_not_exist")


def test_generate_suite_is_deterministic() -> None:
    first = generate_suite([16, 20], samples=3, profile="all", seed=7)
    second = generate_suite([16, 20], samples=3, profile="all", seed=7)
    key = lambda c: (c.bits, c.profile, c.sample_index, c.n, c.p, c.q)  # noqa: E731
    assert [key(c) for c in first] == [key(c) for c in second]
    assert len(first) == 24
    assert all(verify_factors(c.n, (c.p, c.q)) for c in first)


def test_format_duration_buckets() -> None:
    assert _format_duration(0.0005) == "500 µs"
    assert _format_duration(0.25) == "250.00 ms"
    assert _format_duration(2.5) == "2.500 s"
    assert _format_duration(90) == "1.5 min"
    assert _format_duration(7200) == "2.0 h"
    assert _format_duration(86400 * 3) == "3.0 d"
    assert "yr" in _format_duration(86400 * 365.25 * 10)
    assert "e+" in _format_duration(86400 * 365.25 * 2e6) or "yr" in _format_duration(86400 * 365.25 * 2e6)


def test_fit_log2_linear_recovers_known_line() -> None:
    xs = [32.0, 40.0, 48.0, 56.0]
    ys = [2.0 ** (-20 + 0.5 * x) for x in xs]
    fit = _fit_log2_linear(xs, ys)
    assert fit is not None
    slope, intercept = fit
    assert slope == pytest.approx(0.5)
    assert intercept == pytest.approx(-20.0)
    assert _fit_log2_linear([32.0], [1.0]) is None
    assert _fit_log2_linear([32.0, 32.0], [1.0, 2.0]) is None


def test_extrapolated_log2_formats_small_and_huge() -> None:
    assert "min" in _format_extrapolated_log2(10.0)
    huge = _format_extrapolated_log2(200.0)
    assert huge.startswith("~10^") and "yr" in huge


def _report_rows() -> list[CaseResult]:
    rows: list[CaseResult] = []
    for algo, base_time in (("fermat", 0.01), ("pollard_rho", 0.02)):
        for bits, factor in ((32, 1.0), (40, 2.0)):
            rows.append(
                CaseResult(
                    algorithm=algo,
                    category=ALGORITHMS[algo].category,
                    profile="balanced",
                    bits=bits,
                    sample_index=1,
                    n="12345",
                    status="ok",
                    elapsed_sec=base_time * factor,
                    factors=["3", "4115"],
                )
            )
    return rows


def test_markdown_report_shows_preset_when_given() -> None:
    report = build_markdown_report([], [32], ["fermat"], ["balanced"], 15.0, 1, preset="quick")
    assert "Preset=`quick`" in report and "Bits=`32`" in report
    default = build_markdown_report([], [32], ["fermat"], ["balanced"], 15.0, 1)
    assert "Preset=" not in default


def test_markdown_report_contains_leaderboard_chart_and_extrapolation() -> None:
    report = build_markdown_report(_report_rows(), [32, 40], ["fermat", "pollard_rho"], ["balanced"], 12.0, 1)
    assert "# 🔐 RSAKnacker" in report
    assert "Algorithm Leaderboard" in report
    assert "`fermat`" in report and "`pollard_rho`" in report
    assert "✅ 0.01 s" in report and "✅ 0.02 s" in report
    assert "```mermaid" in report
    assert "RSA-2048 Extrapolation" in report
    assert "2048-Bit-Labortest" not in report


def test_markdown_report_adds_2048_note_and_marks_timeouts() -> None:
    rows = _report_rows()
    rows.append(
        CaseResult(
            algorithm="pollard_rho",
            category="baseline",
            profile="close_primes",
            bits=2048,
            sample_index=1,
            n="9",
            status="timeout",
            elapsed_sec=12.0,
        )
    )
    report = build_markdown_report(rows, [32, 40, 2048], ["fermat", "pollard_rho"], ["close_primes"], 12.0, 1)
    assert "2048-Bit-Labortest" in report
    assert "⏱️ >12.00s" in report
    assert "❌ err" in report


class _CallTimeout(Exception):
    pass


def _alarm_handler(signum, frame):
    raise _CallTimeout


@pytest.mark.parametrize("algo_name", sorted(ALGORITHMS))
def test_algorithm_handles_invalid_and_tiny_inputs_fast(algo_name: str, posix_timer) -> None:
    """No algorithm may hang, crash or return a wrong pair on invalid and tiny input."""
    algo = ALGORITHMS[algo_name]
    signal_mod = posix_timer
    previous = signal_mod.signal(signal_mod.SIGALRM, _alarm_handler)
    try:
        for n in (0, 1, 2, 3, 4, 9, 15, 21, 25, 97, 101 * 103, -15):
            signal_mod.setitimer(signal_mod.ITIMER_REAL, 2.0)
            try:
                res = algo.factor(n)
            except _CallTimeout:
                pytest.fail(f"{algo_name}.factor({n}) did not finish within 2 seconds")
            finally:
                signal_mod.setitimer(signal_mod.ITIMER_REAL, 0)
            assert res is None or verify_factors(n, res), f"{algo_name} returned {res!r} for n={n}"
        for prime in (5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 101, 1009):
            signal_mod.setitimer(signal_mod.ITIMER_REAL, 2.0)
            try:
                res = algo.factor(prime)
            except _CallTimeout:
                pytest.fail(f"{algo_name}.factor({prime}) did not finish within 2 seconds")
            finally:
                signal_mod.setitimer(signal_mod.ITIMER_REAL, 0)
            assert res is None, f"{algo_name} returned {res!r} for prime n={prime}"
    finally:
        signal_mod.setitimer(signal_mod.ITIMER_REAL, 0)
        signal_mod.signal(signal_mod.SIGALRM, previous)


@pytest.mark.parametrize("algo_name", ["idea_cpp_siqs", "idea_cpp_uber_hybrid", "idea_cpp_ilp_rho"])
def test_native_engines_repeatable_on_40bit_semiprimes(algo_name: str) -> None:
    algo = ALGORITHMS[algo_name]
    rng = random.Random(f"repeat:{algo_name}")
    for _ in range(6):
        case = generate_semiprime(bits=40, rng=rng, profile="balanced")
        for _ in range(2):
            res = algo.factor(case.n)
            assert verify_factors(case.n, res), f"{algo_name} failed on n={case.n}"
