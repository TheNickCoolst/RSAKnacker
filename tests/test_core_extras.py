from __future__ import annotations

import importlib.util
import json
import math
import random
import signal
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from algorithms import ALGORITHMS, IMPORT_TIME_SEC, get_algorithms
from algorithms.base import verify_factors
from algorithms.trial_division import WHEEL_PRIMES, WHEEL_SIZE, TrialDivisionFactorizer
from benchmarks import worker as worker_mod
from benchmarks.dataset import (
    PROFILES,
    _next_prime,
    _suite_cache_key,
    generate_semiprime,
    generate_suite,
    is_probable_prime,
    load_cached_suite,
)
from benchmarks.status import STATUSES

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".github" / "scripts" / "slop_guard.py"


def _load_guard() -> ModuleType:
    spec = importlib.util.spec_from_file_location("slop_guard_extras", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


slop_guard = _load_guard()


def test_profiles_define_descriptions_and_order() -> None:
    assert list(PROFILES) == ["balanced", "close_primes", "smooth", "unbalanced"]
    assert all(description.strip() for description in PROFILES.values())
    with pytest.raises(ValueError) as excinfo:
        generate_semiprime(bits=32, rng=random.Random(1), profile="nope")
    message = str(excinfo.value)
    assert "nope" in message
    for profile in PROFILES:
        assert profile in message
    suite = generate_suite([32], samples=1, profile="all", seed=2)
    order = list(dict.fromkeys(case.profile for case in suite))
    assert order == list(PROFILES)


def test_carmichael_numbers_are_rejected() -> None:
    for number in (561, 1105, 1729, 2465, 2821, 6601, 8911):
        assert is_probable_prime(number) is False


def test_mersenne_primes_are_accepted() -> None:
    for exponent in (31, 61, 127):
        assert is_probable_prime((1 << exponent) - 1) is True
    assert is_probable_prime((1 << 32) - 1) is False


def test_next_prime_returns_next_prime() -> None:
    assert _next_prime(100) == 101
    assert _next_prime(101) == 101
    candidate = _next_prime(1 << 20)
    assert candidate >= 1 << 20 and is_probable_prime(candidate)
    assert not any(is_probable_prime(value) for value in range(1 << 20, candidate))


def test_suite_profile_all_counts() -> None:
    suite = generate_suite([32, 40], samples=2, profile="all", seed=4)
    assert len(suite) == 4 * 2 * 2
    assert {case.profile for case in suite} == set(PROFILES)
    assert all(case.p * case.q == case.n for case in suite)


def test_cache_key_ignores_bit_order_and_uses_profile() -> None:
    assert _suite_cache_key([40, 32], 2, "balanced", 7) == _suite_cache_key([32, 40], 2, "balanced", 7)
    assert _suite_cache_key([32], 2, "balanced", 7) != _suite_cache_key([32], 2, "smooth", 7)
    assert _suite_cache_key([32], 2, "balanced", 7) != _suite_cache_key([32], 2, "balanced", 8)


def test_cached_suite_rejects_wrong_key(tmp_path: Path) -> None:
    path = tmp_path / "suite-abc.json"
    payload = {"version": 1, "key": "other", "cases": []}
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert load_cached_suite(tmp_path, "abc") is None
    payload["key"] = "abc"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert load_cached_suite(tmp_path, "abc") == []


def test_ecm_stage2_factor_constant() -> None:
    import algorithms.ecm as ecm_mod

    assert ecm_mod.STAGE2_FACTOR == 10
    doc = ecm_mod.__doc__ or ""
    assert "Stage 2 bound B2: 10 * B1" in doc


def test_trial_division_wheel_size_is_product() -> None:
    assert WHEEL_SIZE == math.prod(WHEEL_PRIMES) == 510510


def test_pollard_p1_public_constants_and_aliases() -> None:
    import algorithms.pollard_p1 as p1_mod

    assert p1_mod.BASES == p1_mod._BASES == (2, 3, 5, 7, 11)
    assert p1_mod.BOUNDS == p1_mod._BOUNDS == (2_000, 20_000, 100_000, 500_000)


def test_williams_public_constants_and_aliases() -> None:
    import algorithms.williams_p_plus_1 as wpp_mod

    assert wpp_mod.SEED_VALUES == wpp_mod._SEED_VALUES == (3, 5, 7, 11, 13, 17)
    assert wpp_mod.BOUNDS == wpp_mod._BOUNDS == (2_000, 15_000, 60_000)


def test_fermat_lehman_factors_squares() -> None:
    algo = ALGORITHMS["idea_fermat_lehman"]
    for prime in (101, 7919):
        assert algo.factor(prime * prime) == (prime, prime)


def test_trial_division_returns_ascending_factors() -> None:
    algo = TrialDivisionFactorizer()
    for n in (15, 3 * 101, 101 * 103, 1009 * 1013):
        result = algo.factor(n)
        assert result is not None and result[0] <= result[1] and result[0] * result[1] == n


def test_run_native_rejects_invalid_inputs() -> None:
    import algorithms.cpp_factorizers as cpp_mod

    for bad in (True, False, 0, 1, 3, -15, 1 << 250):
        assert cpp_mod._run_native("rho", bad) is None
    assert cpp_mod._run_native("rho", 7919) is None


def test_native_status_has_expected_keys() -> None:
    from algorithms.cpp_factorizers import native_status

    status = native_status()
    assert set(status) == {"version", "fingerprint", "mode", "loaded", "load_sec", "error"}
    assert status["mode"] in {"shared", "binary", "none"}


def test_native_mode_map_covers_all_ids() -> None:
    import algorithms.cpp_factorizers as cpp_mod

    assert sorted(cpp_mod._MODE_MAP.values()) == list(range(len(cpp_mod._MODE_MAP)))
    assert cpp_mod._MODE_MAP["trial"] == 11 and cpp_mod._MODE_MAP["rho"] == 0


def test_verify_factors_accepts_large_products() -> None:
    p = (1 << 127) - 1
    q = (1 << 61) - 1
    assert verify_factors(p * q, (p, q)) is True
    assert verify_factors(4, (2, 2)) is True
    assert verify_factors(0, (0, 0)) is False


def test_import_time_and_algorithm_selection() -> None:
    assert IMPORT_TIME_SEC >= 0 and math.isfinite(IMPORT_TIME_SEC)
    all_names = [algo.name for algo in get_algorithms("all")]
    assert [algo.name for algo in get_algorithms("")] == all_names
    spaced = [algo.name for algo in get_algorithms("fermat, pollard_rho")]
    assert spaced == ["fermat", "pollard_rho"]


def test_status_constants_are_complete() -> None:
    assert STATUSES == ("ok", "timeout", "failed", "error")


def test_peak_rss_kb_returns_int_or_none() -> None:
    value = worker_mod._peak_rss_kb()
    if worker_mod.resource is None:
        assert value is None
    else:
        assert isinstance(value, int) and value > 0


def test_measure_reports_failed_for_invalid_result(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ALGORITHMS["fermat"], "factor", lambda n: None)
    status, _elapsed, factors, error, _peak = worker_mod._measure("fermat", 15)
    assert status == "failed"
    assert factors is None
    assert error == "Invalid result: None"


def test_apply_worker_limits_without_limits_is_noop() -> None:
    worker_mod._apply_worker_limits(None, None)


def test_format_worker_error_short_and_traceback() -> None:
    try:
        raise ValueError("bad-case")
    except ValueError as exc:
        short = worker_mod.format_worker_error(exc)
        full = worker_mod.format_worker_error(exc, traceback_enabled=True)
    assert short == "ValueError: bad-case"
    assert "Traceback (most recent call last)" in full and "ValueError: bad-case" in full


def test_get_mp_context_returns_context() -> None:
    ctx = worker_mod._get_mp_context()
    assert ctx.get_start_method() in ("fork", "spawn")


def test_worker_sigterm_raises_worker_stop() -> None:
    with pytest.raises(worker_mod._WorkerStop):
        worker_mod._worker_sigterm(signal.SIGTERM, None)


def test_demo_expired_raises_timeout_error() -> None:
    with pytest.raises(TimeoutError):
        worker_mod._demo_expired(signal.SIGALRM, None)


def test_parse_worker_request_rejects_invalid_payloads() -> None:
    invalid: list[object] = [
        [],
        "text",
        {},
        {"n": True},
        {"n": 3},
        {"n": 4, "algorithms": []},
        {"n": 4, "algorithms": ["fermat", "fermat"]},
        {"n": 4, "algorithms": "unknown_algo"},
        {"n": 4, "timeout": 0},
        {"n": 4, "timeout": float("nan")},
    ]
    for payload in invalid:
        with pytest.raises(ValueError):
            worker_mod_request(payload, 5.0)


def worker_mod_request(payload: object, default_timeout: float) -> tuple[int, list[str], float]:
    import benchmarks.runner as runner_mod

    return runner_mod._parse_worker_request(payload, default_timeout)


def test_parse_worker_request_uses_default_timeout() -> None:
    n, names, timeout = worker_mod_request({"n": "10403", "algorithms": "fermat"}, 7.5)
    assert n == 10403 and names == ["fermat"] and timeout == 7.5


def test_parse_worker_request_rejects_bool_timeout() -> None:
    with pytest.raises(ValueError):
        worker_mod_request({"n": 4, "timeout": True}, 5.0)


def test_worker_process_ready_and_startup_time() -> None:
    import benchmarks.runner as runner_mod

    runner_mod._WORKER_START_SECONDS.clear()
    worker = runner_mod._WorkerProcess()
    try:
        assert worker.ready is True
        assert worker.startup_sec > 0
        assert runner_mod._WORKER_START_SECONDS[-1] == worker.startup_sec
    finally:
        worker.stop()


def test_worker_server_skips_blank_lines() -> None:
    requests = "\n\n" + json.dumps({"id": "one", "n": 10403, "algorithms": ["fermat"], "timeout": 5}) + "\n\n"
    proc = subprocess.run(
        [sys.executable, "-m", "benchmarks.runner", "--worker"],
        input=requests,
        capture_output=True,
        text=True,
        cwd=ROOT,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.splitlines()
    assert len(lines) == 1
    response = json.loads(lines[0])
    assert response["id"] == "one" and response["ok"] is True


def test_worker_server_uses_cli_timeout_as_default() -> None:
    request = json.dumps({"id": "default-timeout", "n": 10403, "algorithms": ["fermat"]})
    proc = subprocess.run(
        [sys.executable, "-m", "benchmarks.runner", "--worker", "--timeout", "3"],
        input=request + "\n",
        capture_output=True,
        text=True,
        cwd=ROOT,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    response = json.loads(proc.stdout.splitlines()[0])
    assert response["ok"] is True and response["results"][0]["status"] == "ok"


def test_next_task_id_increases() -> None:
    first = worker_mod._next_task_id()
    second = worker_mod._next_task_id()
    assert second > first


def test_rng_measure_accepts_simple_namespace(monkeypatch: pytest.MonkeyPatch) -> None:
    # Keep a small alias check for the worker task tuple layout.
    outcome = worker_mod._Outcome
    assert outcome is not None
    fake = SimpleNamespace(factor=lambda n: (3, n // 3))
    monkeypatch.setitem(ALGORITHMS, "fermat", fake)
    status, _elapsed, factors, error, _peak = worker_mod._measure("fermat", 15)
    assert status == "ok" and factors == ["3", "5"] and error is None
