from __future__ import annotations

import json
from pathlib import Path
import random
import signal
import sys
import time

import pytest

from algorithms import ALGORITHMS
from algorithms.base import verify_factors
from benchmarks.dataset import BenchmarkCase, generate_semiprime
from benchmarks.runner import _report_writer, main, run_single_case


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


def test_rho_restarts_on_exact_cycle() -> None:
    n = 61 * 233
    assert verify_factors(n, ALGORITHMS["cpp_pollard_rho"].factor(n))


@pytest.mark.parametrize("repeat", [1, 10])
def test_demo_2048(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, repeat: int) -> None:
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    argv = ["runner", "--demo-2048", "--output-dir", str(tmp_path)]
    if repeat > 1:
        argv.extend(["--repeat", str(repeat)])
    monkeypatch.setattr(sys, "argv", argv)
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["input_source"] == "fixtures" and data["preparation_sec"] >= 0
    assert data["config"]["repeat"] == repeat
    assert [(r["run_index"], r["sample_index"]) for r in data["results"]] == [
        (run, sample) for run in range(1, repeat + 1) for sample in range(1, 4)
    ]
    assert len({r["n"] for r in data["results"]}) == 3
    for result in data["results"]:
        assert (result["algorithm"], result["profile"], result["status"]) == ("fermat", "close_primes", "ok")
        n = int(result["n"])
        p, q = map(int, result["factors"])
        assert n.bit_length() == 2048 and 1 < p < q and p * q == n
        assert ALGORITHMS["idea_cpp_uber_hybrid"].factor(n) is None
    report = (tmp_path / "summary.md").read_text()
    assert "2048-Bit-Labortest" in report and "Extrapolation" not in report
    if repeat == 10:
        assert "10 Durchläufe" in report and "30 von 30" in report


def test_interactive_demo_recomputes_each_series(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setattr(sys, "argv", [
        "runner", "--demo-2048", "--repeat", "10", "--interactive", "--output-dir", str(tmp_path),
    ])
    calls = []

    def measure(*args, **kwargs):
        result = run_single_case(*args, **kwargs)
        calls.append(result.n)
        return result

    def next_series():
        data = json.loads((tmp_path / "latest.json").read_text())
        assert len(data["results"]) == 30
        assert [row["n"] for row in data["results"]] == calls[-30:]
        assert "30 von 30" in (tmp_path / "summary.md").read_text()
        if len(calls) == 30:
            (tmp_path / "latest.json").unlink()
            replacement = tmp_path / "replacement.md"
            replacement.write_text("stale" * 1000)
            replacement.replace(tmp_path / "summary.md")
            return ""
        assert "stale" not in (tmp_path / "summary.md").read_text()
        return "q"

    monkeypatch.setattr("benchmarks.runner.run_single_case", measure)
    monkeypatch.setattr("builtins.input", next_series)
    main()
    assert len(calls) == 60 and calls[:30] == calls[30:]


def test_interactive_report_resizes_without_stale_bytes(tmp_path: Path) -> None:
    with _report_writer(tmp_path, interactive=True) as write:
        for text in ["kurz", "ü" * 2048, "ä", "", "neu"]:
            write("summary.md", text.encode("utf-8"))
            assert (tmp_path / "summary.md").read_text(encoding="utf-8") == text


@pytest.mark.skipif(not hasattr(signal, "setitimer"), reason="POSIX timer required")
def test_demo_timeout_restores_timer(monkeypatch: pytest.MonkeyPatch) -> None:
    if signal.getsignal(signal.SIGALRM) != signal.SIG_DFL or signal.getitimer(signal.ITIMER_REAL)[0]:
        pytest.skip("Timer already in use")
    inputs = Path(__file__).parents[1] / "benchmarks" / "demo_2048.txt"
    case = BenchmarkCase(2048, "close_primes", 1, int(inputs.read_text().splitlines()[0]))
    monkeypatch.setattr(ALGORITHMS["fermat"], "factor", lambda n: time.sleep(0.2))
    result = run_single_case("fermat", "baseline", case, 0.01, demo_fixture=True)
    assert result.status == "timeout" and result.elapsed_sec == 0.01
    assert signal.getitimer(signal.ITIMER_REAL) == (0, 0)
    assert signal.getsignal(signal.SIGALRM) == signal.SIG_DFL
