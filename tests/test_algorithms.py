from __future__ import annotations

import csv
import json
import multiprocessing as mp
import os
import random
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

import benchmarks.runner as runner_mod
from algorithms import ALGORITHMS, get_algorithms
from algorithms.base import verify_factors
from benchmarks.dataset import (
    BenchmarkCase,
    RSACase,
    generate_semiprime,
    generate_suite,
    is_probable_prime,
)
from benchmarks.runner import CaseResult, _report_writer, build_markdown_report, main, run_single_case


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


def test_runner_worker_reuse_and_timeout_recovery() -> None:
    rng = random.Random(4242)
    case = generate_semiprime(bits=32, rng=rng, profile="balanced")
    hard = generate_semiprime(bits=72, rng=rng, profile="balanced")
    for _ in range(3):
        res = run_single_case("pollard_rho", "baseline", case, timeout=5)
        assert res.status == "ok" and res.factors is not None
        assert verify_factors(case.n, tuple(map(int, res.factors)))
    timed_out = run_single_case("trial_division", "baseline", hard, timeout=0.05)
    assert timed_out.status == "timeout" and timed_out.elapsed_sec == 0.05
    recovered = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert recovered.status == "ok" and recovered.factors == res.factors


@pytest.mark.parametrize("repeat", [1, 10])
def test_demo_2048(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, repeat: int) -> None:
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
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--demo-2048",
            "--repeat",
            "10",
            "--interactive",
            "--output-dir",
            str(tmp_path),
        ],
    )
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


def test_get_algorithms_unknown_lists_available() -> None:
    with pytest.raises(ValueError) as excinfo:
        get_algorithms("does_not_exist")
    message = str(excinfo.value)
    assert "does_not_exist" in message
    for name in ALGORITHMS:
        assert name in message


def test_runner_worker_crash_recovers() -> None:
    rng = random.Random(77)
    case = generate_semiprime(bits=28, rng=rng, profile="balanced")
    first = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert first.status == "ok"
    assert runner_mod._WORKER is not None
    runner_mod._WORKER._proc.kill()
    runner_mod._WORKER._proc.join(5)
    crashed = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert crashed.status == "error"
    recovered = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert recovered.status == "ok" and recovered.factors == first.factors
    assert runner_mod._WORKER is not None and runner_mod._WORKER.is_alive()


def test_runner_counts_worker_restarts_after_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner_mod, "_WORKER_RESTARTS", 0)
    rng = random.Random(11)
    hard = generate_semiprime(bits=72, rng=rng, profile="balanced")
    res = run_single_case("trial_division", "baseline", hard, timeout=0.05)
    assert res.status == "timeout"
    assert runner_mod._WORKER_RESTARTS >= 1


def test_cli_warmup_runs_extra_case_without_recording(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    original = runner_mod.run_single_case

    def spy(*args, **kwargs):
        calls.append(args[0])
        return original(*args, **kwargs)

    monkeypatch.setattr(runner_mod, "run_single_case", spy)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "2",
            "--timeout",
            "5",
            "--warmup",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert calls == ["fermat", "fermat", "fermat"]
    assert len(data["results"]) == 2
    assert data["config"]["warmup"] is True


def test_cli_bits_file_and_progress_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    bits_file = tmp_path / "bits.txt"
    bits_file.write_text("# Kommentar\n40, 32\n48\n32\n", encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits-file",
            str(bits_file),
            "--algorithms",
            "fermat,pollard_rho",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    out = capsys.readouterr().out
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["bits"] == [32, 40, 48]
    assert data["environment"]["worker_start_sec"] >= 0
    assert data["environment"]["worker_start_sec_avg"] >= 0
    assert "Fall 1 von 6" in out and "Fall 6 von 6" in out

    quiet_dir = tmp_path / "quiet"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--quiet",
            "--output-dir",
            str(quiet_dir),
        ],
    )
    main()
    quiet_out = capsys.readouterr().out
    assert "Fall 1 von" not in quiet_out


def test_generate_suite_progress_callback_and_cli_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    seen: list[tuple[int, int]] = []
    suite = generate_suite(
        [32, 40],
        samples=2,
        profile="balanced",
        seed=3,
        progress=lambda done, total: seen.append((done, total)),
    )
    assert len(suite) == 4
    assert seen == [(1, 4), (2, 4), (3, 4), (4, 4)]

    base = ["runner", "--bits", "32", "--algorithms", "fermat", "--samples", "2", "--timeout", "5"]
    monkeypatch.setattr(sys, "argv", [*base, "--output-dir", str(tmp_path / "loud")])
    main()
    out = capsys.readouterr().out
    assert "Erzeuge Fall 1 von 2" in out and "Erzeuge Fall 2 von 2" in out

    monkeypatch.setattr(sys, "argv", [*base, "--quiet", "--output-dir", str(tmp_path / "quiet")])
    main()
    assert "Erzeuge Fall" not in capsys.readouterr().out


def test_cpp_trial_division_idea_registered_and_factors(make_semiprime) -> None:
    from algorithms.cpp_factorizers import CppTrialDivisionIdea

    algo = ALGORITHMS["idea_cpp_trial_division"]
    assert isinstance(algo, CppTrialDivisionIdea)
    assert algo.category == "idea"
    assert algo.factor(1) is None and algo.factor(4) == (2, 2)
    for profile in ("balanced", "close_primes", "smooth", "unbalanced"):
        case = make_semiprime(bits=24, profile=profile, seed=17)
        res = algo.factor(case.n)
        assert res is not None and verify_factors(case.n, res)
    for prime in (5, 101, 7919):
        assert algo.factor(prime) is None


def test_cli_bits_file_missing_exits_with_code_2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits-file",
            str(tmp_path / "missing.txt"),
            "--bits",
            "32",
        ],
    )
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2


def test_leaderboard_sort_by_max_bits() -> None:
    rows = [
        CaseResult(
            algorithm="fermat",
            category="baseline",
            profile="balanced",
            bits=32,
            sample_index=1,
            n="15",
            status="ok",
            elapsed_sec=0.5,
            factors=["3", "5"],
        ),
        CaseResult(
            algorithm="fermat",
            category="baseline",
            profile="balanced",
            bits=64,
            sample_index=1,
            n="15",
            status="ok",
            elapsed_sec=0.5,
            factors=["3", "5"],
        ),
        CaseResult(
            algorithm="pollard_rho",
            category="baseline",
            profile="balanced",
            bits=32,
            sample_index=1,
            n="15",
            status="ok",
            elapsed_sec=0.01,
            factors=["3", "5"],
        ),
    ]
    args = (rows, [32, 64], ["fermat", "pollard_rho"], ["balanced"], 15.0, 1)
    default_report = build_markdown_report(*args)
    bits_report = build_markdown_report(*args, leaderboard_sort="max_bits")
    assert default_report.index("| #1 | `pollard_rho`") < default_report.index("| #2 | `fermat`")
    assert bits_report.index("| #1 | `fermat`") < bits_report.index("| #2 | `pollard_rho`")


def test_environment_cpu_and_memory_fields(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    env = data["environment"]
    assert isinstance(env["cpu_model"], str) and env["cpu_model"]
    assert env["cpu_count_logical"] >= 1
    assert env["cpu_count_physical"] is None or env["cpu_count_physical"] >= 1
    assert isinstance(data["results"][0]["peak_rss_kb"], int)
    assert data["results"][0]["peak_rss_kb"] > 0
    assert env["algorithm_import_sec"] > 0
    assert env["native_load_sec"] >= 0
    native = env["native_library"]
    assert native["version"] and isinstance(native["fingerprint"], str)
    assert len(native["fingerprint"]) == 16
    assert native["mode"] in ("shared", "binary", "none")
    assert isinstance(native["loaded"], bool)
    assert native["load_sec"] == env["native_load_sec"]


def test_preload_native_library_is_idempotent_and_timed() -> None:
    import algorithms.cpp_factorizers as cpp

    first = cpp.preload_native_library()
    second = cpp.preload_native_library()
    assert first is not None and first >= 0
    assert second == first
    assert cpp.native_status()["load_sec"] == round(first, 6)


def test_native_missing_compiler_reports_clear_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import algorithms.cpp_factorizers as cpp

    source = Path(__file__).parents[1] / "native" / "fast_factor.cpp"
    monkeypatch.setattr(cpp, "_SO_PATH", tmp_path / "libfast_factor.so")
    monkeypatch.setattr(cpp, "_BIN_PATH", tmp_path / "fast_factor")
    monkeypatch.setattr(cpp, "_SRC_PATH", source)
    monkeypatch.setattr(cpp, "_LIB_CACHE", None)
    monkeypatch.setattr(cpp, "_NATIVE_PRELOADED", False)
    monkeypatch.setattr(cpp, "_NATIVE_LOAD_SEC", None)
    monkeypatch.setattr(cpp, "_NATIVE_LOAD_ERROR", None)
    monkeypatch.setattr(cpp.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError) as excinfo:
        cpp._load_shared_lib()
    message = str(excinfo.value)
    assert "g++" in message and "compiler" in message.lower()
    assert "libfast_factor.so" in message
    load_sec = cpp.preload_native_library()
    assert load_sec is not None and load_sec >= 0
    status = cpp.native_status()
    assert status["loaded"] is False and status["mode"] == "none"
    assert "g++" in str(status["error"])


def test_help_contains_cli_examples(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--help"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 0
    out = capsys.readouterr().out
    assert "examples:" in out
    assert "--preset quick" in out and "--compare" in out and "--no-isolation" in out


def test_mermaid_curves_for_multiple_profiles() -> None:
    rows = []
    for prof in ("balanced", "close_primes"):
        for bits in (32, 40):
            rows.append(
                CaseResult(
                    algorithm="fermat",
                    category="baseline",
                    profile=prof,
                    bits=bits,
                    sample_index=1,
                    n="15",
                    status="ok",
                    elapsed_sec=0.01 * bits,
                    factors=["3", "5"],
                )
            )
    report = build_markdown_report(rows, [32, 40], ["fermat"], ["balanced", "close_primes"], 15.0, 1)
    assert "Fastest Runtime Curve (`balanced`)" in report
    assert "Fastest Runtime Curve (`close_primes`)" in report
    assert report.count("xychart-beta") == 2


def test_timeout_mermaid_chart_only_when_timeouts_exist() -> None:
    ok = CaseResult(
        algorithm="fermat",
        category="baseline",
        profile="balanced",
        bits=32,
        sample_index=1,
        n="15",
        status="ok",
        elapsed_sec=0.01,
        factors=["3", "5"],
    )
    timeout = CaseResult(
        algorithm="pollard_rho",
        category="baseline",
        profile="balanced",
        bits=32,
        sample_index=1,
        n="15",
        status="timeout",
        elapsed_sec=15.0,
    )
    with_timeout = build_markdown_report([ok, timeout], [32], ["fermat", "pollard_rho"], ["balanced"], 15.0, 1)
    assert "Timeout Counts" in with_timeout
    assert "bar [0, 1]" in with_timeout
    without_timeout = build_markdown_report([ok], [32], ["fermat"], ["balanced"], 15.0, 1)
    assert "Timeout Counts" not in without_timeout


def test_cli_compare_against_previous_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    previous_dir = tmp_path / "previous"
    current_dir = tmp_path / "current"
    base_argv = [
        "runner",
        "--bits",
        "32",
        "--algorithms",
        "fermat",
        "--samples",
        "1",
        "--timeout",
        "5",
        "--quiet",
    ]
    monkeypatch.setattr(sys, "argv", [*base_argv, "--output-dir", str(previous_dir)])
    main()
    monkeypatch.setattr(
        sys,
        "argv",
        [
            *base_argv,
            "--compare",
            str(previous_dir / "latest.json"),
            "--output-dir",
            str(current_dir),
        ],
    )
    main()
    data = json.loads((current_dir / "latest.json").read_text())
    rows = data["comparison"]
    assert len(rows) == 1
    row = rows[0]
    assert (row["algorithm"], row["profile"], row["bits"]) == ("fermat", "balanced", 32)
    assert row["previous_sec"] > 0 and row["current_sec"] > 0
    assert row["delta_sec"] == pytest.approx(row["current_sec"] - row["previous_sec"], abs=1e-5)
    summary = (current_dir / "summary.md").read_text()
    assert "Vergleich mit vorherigem Lauf" in summary
    assert "| Algorithm | Profil | Bits | Previous | Current | Delta | Factor |" in summary


def test_cli_compare_invalid_file_exits_with_code_2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("not json", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["runner", "--bits", "32", "--compare", str(bad)])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2


def test_worker_ready_handshake_and_startup_time() -> None:
    worker = runner_mod._WorkerProcess()
    try:
        assert worker.ready is True
        assert worker.startup_sec > 0
        assert runner_mod._WORKER_START_SECONDS[-1] == worker.startup_sec
    finally:
        worker.stop()


@pytest.mark.skipif(not hasattr(signal, "SIGTERM"), reason="POSIX SIGTERM required")
def test_worker_handles_sigterm_cleanly() -> None:
    worker = runner_mod._WorkerProcess()
    try:
        assert worker.ready
        worker._proc.terminate()
        worker._proc.join(3)
        assert not worker.is_alive()
        assert worker._proc.exitcode == 0
    finally:
        worker._close_queues()


@pytest.mark.skipif(runner_mod.resource is None, reason="resource module required")
def test_apply_worker_limits_sets_resource_limits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []
    monkeypatch.setattr(runner_mod.resource, "setrlimit", lambda kind, values: calls.append((kind, values)))
    runner_mod._apply_worker_limits(128, 3)
    assert (runner_mod.resource.RLIMIT_AS, (128 * 1024 * 1024, 128 * 1024 * 1024)) in calls
    assert (runner_mod.resource.RLIMIT_CPU, (3, 3)) in calls


def test_mp_context_uses_spawn_without_fork(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mp, "get_all_start_methods", lambda: ["spawn"])
    assert runner_mod._get_mp_context().get_start_method() == "spawn"


@pytest.mark.skipif("fork" not in mp.get_all_start_methods(), reason="fork context unavailable")
def test_mp_context_prefers_fork_when_available(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mp, "get_all_start_methods", lambda: ["spawn", "fork"])
    assert runner_mod._get_mp_context().get_start_method() == "fork"


def test_worker_queue_choice_documented_with_simplequeue_measurement() -> None:
    doc = runner_mod._WorkerProcess.__doc__ or ""
    assert "SimpleQueue" in doc and "Queue" in doc
    assert "42.0 us/message" in doc and "23.0 us/message" in doc
    assert "get_nowait" in doc and "cancel_join_thread" in doc


def test_spawn_worker_roundtrip_with_main_guard(tmp_path: Path) -> None:
    repo_root = Path(runner_mod.__file__).resolve().parents[1]
    script = tmp_path / "spawn_worker_check.py"
    script.write_text(
        "from __future__ import annotations\n"
        "import multiprocessing as mp\n"
        "import benchmarks.runner as runner\n"
        "from benchmarks.dataset import BenchmarkCase\n"
        "def main() -> None:\n"
        "    runner._get_mp_context = lambda: mp.get_context('spawn')\n"
        "    case = BenchmarkCase(32, 'balanced', 1, 15)\n"
        "    res = runner.run_single_case('fermat', 'baseline', case, timeout=10)\n"
        "    runner._shutdown_worker()\n"
        "    print(res.status, res.factors, res.error)\n"
        "if __name__ == '__main__':\n"
        "    main()\n",
        encoding="utf-8",
    )
    env = dict(os.environ, PYTHONPATH=str(repo_root))
    proc = subprocess.run(
        [sys.executable, str(script)],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "ok ['3', '5'] None" in proc.stdout
    source = Path(runner_mod.__file__).read_text(encoding="utf-8")
    assert 'if __name__ == "__main__":\n    main()' in source


def test_importing_runner_module_does_not_start_cli() -> None:
    repo_root = Path(runner_mod.__file__).resolve().parents[1]
    proc = subprocess.run(
        [sys.executable, "-c", "import benchmarks.runner"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0 and proc.stdout == "" and proc.stderr == ""


def test_custom_idea_template_contract() -> None:
    from algorithms.base import Factorizer
    from algorithms.custom_idea_template import CustomIdeaTemplate

    template = CustomIdeaTemplate()
    assert issubclass(CustomIdeaTemplate, Factorizer)
    assert template.name == "custom_idea_template" and template.name not in ALGORITHMS
    assert template.description.strip()
    assert template.category == "idea"
    assert isinstance(template.last_stats, dict)
    doc = CustomIdeaTemplate.__doc__ or ""
    assert "last_stats" in doc and "algorithms/__init__.py" in doc and "verify_factors" in doc
    with pytest.raises(NotImplementedError):
        template.factor(15)
    assert isinstance(template.last_stats, dict)


def test_cli_no_isolation_skips_worker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--no-isolation",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["no_isolation"] is True
    assert data["results"][0]["status"] == "ok"
    assert runner_mod._WORKER is None
    assert data["environment"]["worker_start_sec"] is None


def test_cli_worker_limit_flags_and_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--memory-limit-mb",
            "512",
            "--cpu-limit-sec",
            "10",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["memory_limit_mb"] == 512
    assert data["config"]["cpu_limit_sec"] == 10
    assert data["results"][0]["status"] == "ok"
    for flag in ("--memory-limit-mb", "--cpu-limit-sec"):
        monkeypatch.setattr(sys, "argv", ["runner", "--bits", "32", flag, "0"])
        with pytest.raises(SystemExit) as excinfo:
            main()
        assert excinfo.value.code == 2
        assert flag in capsys.readouterr().err
    runner_mod._WORKER_MEMORY_LIMIT_MB = None
    runner_mod._WORKER_CPU_LIMIT_SEC = None


def test_ecm_stage2_finds_factor_and_documents_limits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import algorithms.ecm as ecm_mod

    n = 101 * 103
    assert ecm_mod._ecm_stage2(n, 7, 1, 1, [17]) == 101
    assert ecm_mod.ECMFactorizer().factor(n) in ((101, 103), (103, 101))
    doc = ecm_mod.__doc__ or ""
    assert "Stage 2" in doc and "64" in doc and "B1" in doc and "B2" in doc

    assert ecm_mod._ecm_stage2(n, 7, 1, 1, []) is None
    monkeypatch.setattr(ecm_mod, "_montgomery_ladder", lambda k, x, z, a24, n: (0, 0))
    assert ecm_mod._ecm_stage2(n, 7, 1, 1, [17, 19]) is None
    monkeypatch.setattr(ecm_mod, "_montgomery_ladder", lambda k, x, z, a24, n: (0, n))
    assert ecm_mod._ecm_stage2(n, 7, 1, 1, [17]) is None

    calls = []
    monkeypatch.setattr(ecm_mod, "_montgomery_ladder", lambda k, x, z, a24, n: (x, z))

    def fake_stage2(*args, **kwargs):
        calls.append(args)
        return 7

    monkeypatch.setattr(ecm_mod, "_ecm_stage2", fake_stage2)
    res = ecm_mod.ECMFactorizer().factor(7 * 11)
    assert res == (7, 11) and calls


def test_load_cases_from_csv_and_validation(tmp_path: Path) -> None:
    from benchmarks.runner import load_cases_from_csv

    with_header = tmp_path / "with_header.csv"
    with_header.write_text("n,note\n15,small\n21,small\n143,larger\n", encoding="utf-8")
    cases = load_cases_from_csv(with_header)
    assert [(c.n, c.bits, c.profile, c.sample_index) for c in cases] == [
        (15, 4, "csv", 1),
        (21, 5, "csv", 2),
        (143, 8, "csv", 3),
    ]
    headerless = tmp_path / "headerless.csv"
    headerless.write_text(" 15 \n\n21\n", encoding="utf-8")
    assert [c.n for c in load_cases_from_csv(headerless)] == [15, 21]
    invalid = {
        "empty.csv": "\n\n",
        "header.csv": "bits,note\n4,15\n",
        "word.csv": "n\nabc\n",
        "tiny.csv": "n\n1\n",
        "dupe.csv": "n\n15\n15\n",
    }
    for name, content in invalid.items():
        path = tmp_path / name
        path.write_text(content, encoding="utf-8")
        with pytest.raises(ValueError):
            load_cases_from_csv(path)
    with pytest.raises(ValueError):
        load_cases_from_csv(tmp_path / "missing.csv")


def test_cli_input_csv_runs_custom_cases(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    csv_path = tmp_path / "cases.csv"
    csv_path.write_text("n\n15\n21\n143\n", encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--input-csv",
            str(csv_path),
            "--algorithms",
            "fermat",
            "--timeout",
            "5",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["input_source"] == "csv"
    assert data["config"]["profile"] == "csv"
    assert data["config"]["bits"] == [4, 5, 8]
    assert [row["n"] for row in data["results"]] == ["15", "21", "143"]
    assert all(row["profile"] == "csv" and row["status"] == "ok" for row in data["results"])
    assert "Profil: `csv`" in (tmp_path / "summary.md").read_text()


def test_cli_input_csv_errors_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "bad.csv"
    bad.write_text("n\nabc\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["runner", "--input-csv", str(bad), "--bits", "32"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert "--input-csv" in capsys.readouterr().err
    monkeypatch.setattr(sys, "argv", ["runner", "--input-csv", str(bad), "--demo-2048"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2


def test_worker_task_ids_are_unique() -> None:
    ids = [runner_mod._next_task_id() for _ in range(5)]
    assert len(set(ids)) == len(ids) and all(task_id > 0 for task_id in ids)


def test_worker_discards_stale_reply_for_old_task_id() -> None:
    worker = runner_mod._WorkerProcess()
    try:
        rng = random.Random(5)
        case = generate_semiprime(bits=28, rng=rng, profile="balanced")
        worker._results.put((0, "ok", 0.001, ["1", "1"], None, None))
        outcome = worker.run("pollard_rho", case.n, timeout=5)
        assert outcome[0] == "ok"
        factors = outcome[2]
        assert factors is not None
        assert verify_factors(case.n, tuple(map(int, factors)))
    finally:
        worker.stop()


def test_worker_restart_reasons_timeout_and_crash(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner_mod, "_WORKER_RESTARTS", 0)
    monkeypatch.setattr(runner_mod, "_WORKER_RESTART_REASONS", {"timeout": 0, "crash": 0})
    rng = random.Random(12)
    hard = generate_semiprime(bits=72, rng=rng, profile="balanced")
    timed_out = run_single_case("trial_division", "baseline", hard, timeout=0.05)
    assert timed_out.status == "timeout"
    assert runner_mod._WORKER_RESTART_REASONS == {"timeout": 1, "crash": 0}
    assert runner_mod._WORKER_RESTARTS == 1

    case = generate_semiprime(bits=28, rng=rng, profile="balanced")
    first = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert first.status == "ok" and runner_mod._WORKER is not None
    runner_mod._WORKER._proc.kill()
    runner_mod._WORKER._proc.join(5)
    crashed = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert crashed.status == "error"
    assert runner_mod._WORKER_RESTART_REASONS == {"timeout": 1, "crash": 1}
    recovered = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert recovered.status == "ok" and recovered.factors == first.factors
    assert sum(runner_mod._WORKER_RESTART_REASONS.values()) == runner_mod._WORKER_RESTARTS


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def test_worker_restart_leaves_no_orphan_child_processes() -> None:
    runner_mod._shutdown_worker()
    rng = random.Random(34)
    case = generate_semiprime(bits=32, rng=rng, profile="balanced")
    hard = generate_semiprime(bits=72, rng=rng, profile="balanced")
    first = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert first.status == "ok" and runner_mod._WORKER is not None
    pid_before_timeout = runner_mod._WORKER._proc.pid
    timed_out = run_single_case("trial_division", "baseline", hard, timeout=0.05)
    assert timed_out.status == "timeout"
    assert not _pid_alive(pid_before_timeout)
    after_timeout = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert after_timeout.status == "ok" and runner_mod._WORKER is not None
    pid_before_crash = runner_mod._WORKER._proc.pid
    runner_mod._WORKER._proc.kill()
    runner_mod._WORKER._proc.join(5)
    crashed = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert crashed.status == "error"
    assert not _pid_alive(pid_before_crash)
    recovered = run_single_case("pollard_rho", "baseline", case, timeout=5)
    assert recovered.status == "ok" and recovered.factors == first.factors
    assert runner_mod._WORKER is not None
    current_pid = runner_mod._WORKER._proc.pid
    assert _pid_alive(current_pid)
    live_children = [proc.pid for proc in mp.active_children() if proc.is_alive()]
    assert live_children == [current_pid]


def test_worker_stop_skips_sentinel_when_process_already_dead() -> None:
    worker = runner_mod._WorkerProcess()
    worker._proc.kill()
    worker._proc.join(5)
    calls = []

    def fail_put(*args, **kwargs):
        calls.append(args)
        raise AssertionError("dead worker must not get a stop sentinel")

    worker._tasks.put = fail_put  # type: ignore[method-assign]
    worker.stop()
    assert calls == []
    assert not worker.is_alive() and worker._proc.exitcode is not None


def test_cli_csv_export(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "2",
            "--timeout",
            "5",
            "--quiet",
            "--csv",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    with (tmp_path / "results.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == len(data["results"]) == 2
    assert list(rows[0]) == [
        "algorithm",
        "category",
        "profile",
        "bits",
        "sample_index",
        "run_index",
        "n",
        "status",
        "elapsed_sec",
        "peak_rss_kb",
        "factors",
        "error",
    ]
    assert rows[0]["peak_rss_kb"] != ""
    for row, result in zip(rows, data["results"], strict=True):
        assert row["algorithm"] == result["algorithm"] == "fermat"
        assert row["n"] == result["n"] and row["status"] == "ok"
        p, q = map(int, row["factors"].split("*"))
        assert p * q == int(row["n"])
        assert row["error"] == ""


def test_cli_compact_json_is_smaller(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    outputs = {}
    for name, extra in (("pretty", []), ("compact", ["--compact-json"])):
        out = tmp_path / name
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "runner",
                "--bits",
                "32",
                "--algorithms",
                "fermat",
                "--samples",
                "1",
                "--timeout",
                "5",
                "--quiet",
                "--output-dir",
                str(out),
                *extra,
            ],
        )
        main()
        outputs[name] = (out / "latest.json").read_bytes()
    pretty = json.loads(outputs["pretty"])
    compact = json.loads(outputs["compact"])
    assert pretty["config"] == compact["config"]

    def strip_time(rows: list[dict]) -> list[dict]:
        return [{k: v for k, v in row.items() if k not in ("elapsed_sec", "peak_rss_kb")} for row in rows]

    assert strip_time(pretty["results"]) == strip_time(compact["results"])
    assert len(outputs["compact"]) < len(outputs["pretty"])
    assert b"\n" not in outputs["compact"]


def test_step_summary_written_once_per_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    summary = tmp_path / "step-summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--demo-2048",
            "--samples",
            "1",
            "--interactive",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    answers = iter(["", "q"])
    monkeypatch.setattr("builtins.input", lambda: next(answers))
    main()
    text = summary.read_text(encoding="utf-8")
    assert text.count("# 🔐 RSAKnacker") == 1


def test_cli_records_worker_restart_reasons_in_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "72",
            "--algorithms",
            "trial_division",
            "--samples",
            "1",
            "--timeout",
            "0.05",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    env = data["environment"]
    assert env["worker_restarts"] >= 1
    assert env["worker_restart_reasons"]["timeout"] >= 1
    assert env["worker_restart_reasons"]["crash"] == 0
    assert env["worker_restarts"] == sum(env["worker_restart_reasons"].values())


def test_algorithm_registry_contracts() -> None:
    for name, algo in ALGORITHMS.items():
        assert algo.name == name
        assert algo.description.strip()
        assert algo.category in ("baseline", "idea")


def test_trial_division_edge_cases() -> None:
    algo = ALGORITHMS["trial_division"]
    assert algo.factor(1) is None and algo.factor(2) is None and algo.factor(3) is None
    assert algo.factor(4) == (2, 2)
    assert algo.factor(9) == (3, 3)
    assert algo.factor(49) == (7, 7)
    for prime in (5, 101, 7919, 104729):
        assert algo.factor(prime) is None


def test_trial_division_above_wheel() -> None:
    algo = ALGORITHMS["trial_division"]
    for p, q in ((101, 103), (1009, 1013), (7919, 7907)):
        result = algo.factor(p * q)
        assert result is not None and result[0] <= result[1] and result[0] * result[1] == p * q


def test_dataset_validation_and_primality() -> None:
    rng = random.Random(5)
    with pytest.raises(ValueError):
        generate_suite([32], samples=0)
    with pytest.raises(ValueError):
        generate_suite([], samples=1)
    with pytest.raises(ValueError):
        generate_semiprime(8, rng, "balanced")
    with pytest.raises(ValueError):
        generate_suite([8], samples=1)
    assert is_probable_prime(0) is False
    assert is_probable_prime(1) is False
    assert is_probable_prime(-7) is False
    suite = generate_suite([32], samples=2, profile="balanced", seed=1)
    assert all(isinstance(c, RSACase) and c.p * c.q == c.n for c in suite)


def test_cli_list_algorithms(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--list-algorithms"])
    main()
    out = capsys.readouterr().out
    assert len(out.splitlines()) == len(ALGORITHMS)
    for name in ALGORITHMS:
        assert name in out
    assert "baseline" in out and "idea" in out


def test_cli_version(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--version"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 0
    assert runner_mod.RUNNER_VERSION in capsys.readouterr().out


@pytest.mark.parametrize("bad", ["abc", "", "32,abc", "8", "32,8"])
def test_cli_rejects_invalid_bits(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], bad: str
) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--bits", bad, "--algorithms", "fermat"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert "--bits" in capsys.readouterr().err


@pytest.mark.parametrize("flag", ["--timeout", "--samples"])
def test_cli_rejects_non_positive_numbers(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], flag: str
) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", flag, "0"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert flag in capsys.readouterr().err


def test_cli_dedups_sorts_bits_and_records_metadata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "48, 32,48,40",
            "--algorithms",
            "fermat",
            "--profile",
            "close_primes",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["bits"] == [32, 40, 48]
    assert data["schema_version"] == runner_mod.JSON_SCHEMA_VERSION == 1
    assert data["environment"]["runner_version"] == runner_mod.RUNNER_VERSION
    assert data["environment"]["worker_restarts"] == 0
    report = (tmp_path / "summary.md").read_text()
    assert f"**Runner:** {runner_mod.RUNNER_VERSION}" in report
    assert "3 ok, 0 timeout, 0 failed, 0 error" in report
    assert "Legende" in report


def test_markdown_report_handles_empty_results() -> None:
    report = build_markdown_report([], [32], ["fermat"], ["balanced"], 15.0, 1)
    assert "0 ok, 0 timeout, 0 failed, 0 error" in report
    assert "Fehlgeschlagene Fälle" not in report
    assert "Extrapolation" not in report


def test_markdown_report_lists_failed_cases() -> None:
    failed = CaseResult(
        algorithm="fermat",
        category="baseline",
        profile="balanced",
        bits=32,
        sample_index=1,
        n="15",
        status="failed",
        elapsed_sec=0.01,
        error="Invalid | result",
    )
    report = build_markdown_report([failed], [32], ["fermat"], ["balanced"], 15.0, 1)
    assert "Fehlgeschlagene Fälle" in report
    assert "1 failed" in report
    assert "Invalid \\| result" in report
    assert "| `15` | `failed` |" in report


def test_markdown_report_shortens_large_n_in_failed_cases() -> None:
    big_n = "1234567890" * 8
    failed = CaseResult(
        algorithm="fermat",
        category="baseline",
        profile="balanced",
        bits=2048,
        sample_index=1,
        n=big_n,
        status="failed",
        elapsed_sec=0.01,
        error=f"Invalid result for n={big_n}",
    )
    report = build_markdown_report([failed], [2048], ["fermat"], ["balanced"], 15.0, 1)
    assert big_n not in report
    assert report.count("12345678...34567890") == 2
    assert "`12345678...34567890`" in report


def test_markdown_report_uses_median_and_separate_timeout_counts() -> None:
    rows = [
        CaseResult(
            algorithm="fermat",
            category="baseline",
            profile="balanced",
            bits=32,
            sample_index=i,
            n="15",
            status="ok",
            elapsed_sec=t,
            factors=["3", "5"],
        )
        for i, t in enumerate((0.01, 0.02, 0.03, 0.04, 1.0), start=1)
    ]
    rows.append(
        CaseResult(
            algorithm="pollard_rho",
            category="baseline",
            profile="balanced",
            bits=32,
            sample_index=1,
            n="15",
            status="ok",
            elapsed_sec=0.5,
            factors=["3", "5"],
        )
    )
    rows.extend(
        CaseResult(
            algorithm="pollard_rho",
            category="baseline",
            profile="balanced",
            bits=32,
            sample_index=i,
            n="15",
            status="timeout",
            elapsed_sec=15.0,
        )
        for i in (2, 3)
    )
    report = build_markdown_report(rows, [32], ["fermat", "pollard_rho"], ["balanced"], 15.0, 3)
    assert "✅ 0.03 s" in report
    assert "⚠️ 0.50 s (1 ok, 2 timeout)" in report
    assert "Runtime Percentiles" in report
    assert "| `fermat` | 5 | 0.03 s | 0.81 s |" in report
    assert "| `pollard_rho` | 1 | 0.50 s | 0.50 s |" in report


def test_percentile_and_runtime_statistics() -> None:
    assert runner_mod._percentile([10.0], 95.0) == 10.0
    assert runner_mod._median([4.0, 1.0, 3.0, 2.0]) == 2.5
    assert runner_mod._percentile([1.0, 2.0, 3.0, 4.0, 5.0], 95.0) == pytest.approx(4.8)
    rows = [
        CaseResult(
            algorithm="fermat",
            category="baseline",
            profile="balanced",
            bits=32,
            sample_index=i,
            n="15",
            status="ok",
            elapsed_sec=t,
            factors=["3", "5"],
        )
        for i, t in enumerate((0.01, 0.02, 0.03, 0.04, 1.0), start=1)
    ]
    stats = runner_mod._runtime_statistics(rows)
    assert stats["fermat"] == {
        "ok_count": 5,
        "median_sec": 0.03,
        "p50_sec": 0.03,
        "p95_sec": pytest.approx(0.808),
    }


def test_cli_writes_statistics_to_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat,pollard_rho",
            "--profile",
            "balanced",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert set(data["statistics"]) == {"fermat", "pollard_rho"}
    for stat in data["statistics"].values():
        assert stat["ok_count"] == 1
        assert stat["p50_sec"] == stat["median_sec"]
        assert stat["p95_sec"] >= stat["median_sec"]
    summary = (tmp_path / "summary.md").read_text()
    assert "Runtime Percentiles" in summary


def test_cli_rejects_duplicate_algorithms(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--algorithms", "fermat, fermat", "--bits", "32"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert "duplicate" in capsys.readouterr().err


def test_cli_tolerates_spaces_in_lists(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            " 32 , 40 ",
            "--algorithms",
            " fermat , pollard_rho ",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["bits"] == [32, 40]
    assert data["config"]["algorithms"] == ["fermat", "pollard_rho"]


def test_presets_are_sorted_and_valid() -> None:
    assert set(runner_mod.PRESETS) == {"quick", "standard", "extreme"}
    for sizes in runner_mod.PRESETS.values():
        assert list(sizes) == sorted(set(sizes))
        assert all(size >= 16 for size in sizes)


def test_cli_preset_quick_sets_bits_and_reports(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--preset",
            "quick",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["preset"] == "quick"
    assert data["config"]["bits"] == [32, 40, 48, 56]
    assert len(data["results"]) == 4
    assert all(row["status"] == "ok" for row in data["results"])
    assert "Preset=`quick`" in (tmp_path / "summary.md").read_text()


def test_cli_preset_overrides_bits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--preset",
            "extreme",
            "--bits",
            "16,20",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--dry-run",
            "--output-dir",
            str(tmp_path / "out"),
        ],
    )
    main()
    out = capsys.readouterr().out
    assert "Dry run: 7 cases" in out and "48-bit" in out and "16-bit" not in out


def test_cli_rejects_unknown_preset(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--preset", "turbo"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert "--preset" in capsys.readouterr().err


def test_cli_demo_2048_overrides_preset(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--demo-2048",
            "--preset",
            "quick",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["bits"] == [2048]
    assert data["config"]["preset"] is None


def test_cli_dry_run_prints_cases_without_measuring(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--dry-run",
            "--output-dir",
            str(tmp_path / "out"),
        ],
    )
    main()
    out = capsys.readouterr().out
    assert "Dry run: 1 cases" in out and "n=" in out
    assert not (tmp_path / "out").exists()


def test_cli_quiet_suppresses_terminal_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--quiet",
            "--timeout",
            "5",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    assert capsys.readouterr().out == ""
    assert (tmp_path / "latest.json").exists() and (tmp_path / "summary.md").exists()


@pytest.mark.parametrize("flag", ["--repeat", "--interactive"])
def test_cli_demo_only_flags_are_validated(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], flag: str
) -> None:
    argv = ["runner", flag] + (["2"] if flag == "--repeat" else [])
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert f"{flag} requires --demo-2048" in capsys.readouterr().err


def test_cli_demo_2048_overrides_other_options(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--demo-2048",
            "--samples",
            "1",
            "--bits",
            "32",
            "--profile",
            "smooth",
            "--algorithms",
            "fermat",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["bits"] == [2048]
    assert data["config"]["profile"] == "close_primes"
    assert data["config"]["algorithms"] == ["fermat"]


def test_cli_list_algorithms_skips_measurement(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(*args, **kwargs):
        raise AssertionError("measurement must not run")

    monkeypatch.setattr(runner_mod, "run_single_case", fail)
    monkeypatch.setattr(sys, "argv", ["runner", "--list-algorithms", "--bits", "32"])
    main()
    assert len(capsys.readouterr().out.splitlines()) == len(ALGORITHMS)


def test_cli_parallel_jobs_matches_sequential(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    base = [
        "runner",
        "--bits",
        "32,40",
        "--algorithms",
        "fermat,pollard_rho",
        "--samples",
        "1",
        "--timeout",
        "5",
        "--quiet",
    ]
    monkeypatch.setattr(sys, "argv", [*base, "--output-dir", str(tmp_path / "seq")])
    main()
    monkeypatch.setattr(sys, "argv", [*base, "--jobs", "2", "--output-dir", str(tmp_path / "par")])
    main()
    seq = json.loads((tmp_path / "seq" / "latest.json").read_text())
    par = json.loads((tmp_path / "par" / "latest.json").read_text())
    assert seq["config"]["parallel"] is False and seq["config"]["jobs"] == 1
    assert par["config"]["parallel"] is True and par["config"]["jobs"] == 2

    def key(row: dict) -> tuple[str, str, int, int, int]:
        return (row["algorithm"], row["profile"], row["bits"], row["sample_index"], row["run_index"])

    def summary(rows: list[dict]) -> list[tuple]:
        return sorted((key(row), row["n"], row["status"], row["factors"]) for row in rows)

    assert summary(par["results"]) == summary(seq["results"])
    assert len(par["results"]) == 4 and all(row["status"] == "ok" for row in par["results"])
    assert "Parallel=`2 workers`" in (tmp_path / "par" / "summary.md").read_text()
    assert "Parallel=" not in (tmp_path / "seq" / "summary.md").read_text()


def test_cli_rejects_parallel_jobs_below_one(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--jobs", "0", "--dry-run"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2


def test_markdown_report_shows_parallel_when_enabled() -> None:
    report = build_markdown_report([], [32], ["fermat"], ["balanced"], 15.0, 1, jobs=2, parallel=True)
    assert "Parallel=`2 workers`" in report and "timings may be distorted" in report
    assert "Parallel=" not in build_markdown_report([], [32], ["fermat"], ["balanced"], 15.0, 1)


def test_markdown_report_without_successes_and_timeout_counts() -> None:
    timeout = CaseResult(
        algorithm="fermat",
        category="baseline",
        profile="balanced",
        bits=32,
        sample_index=1,
        n="15",
        status="timeout",
        elapsed_sec=15.0,
    )
    ok = CaseResult(
        algorithm="pollard_rho",
        category="baseline",
        profile="balanced",
        bits=32,
        sample_index=1,
        n="15",
        status="ok",
        elapsed_sec=0.01,
        factors=["3", "5"],
    )
    report = build_markdown_report([timeout, ok], [32], ["fermat", "pollard_rho"], ["balanced"], 15.0, 1)
    assert "1 ok, 1 timeout, 0 failed, 0 error" in report
    assert "| `fermat` | 📏 BASE | — | 0 | 1 |" in report
    assert report == report.rstrip("\n") + "\n" and not report.endswith("\n\n")


def test_markdown_tables_use_two_decimals() -> None:
    rows = [
        CaseResult(
            algorithm="fermat",
            category="baseline",
            profile="balanced",
            bits=32,
            sample_index=1,
            n="15",
            status="ok",
            elapsed_sec=0.0123,
            factors=["3", "5"],
        ),
        CaseResult(
            algorithm="pollard_rho",
            category="baseline",
            profile="balanced",
            bits=32,
            sample_index=1,
            n="15",
            status="timeout",
            elapsed_sec=12.0,
        ),
    ]
    report = build_markdown_report(rows, [32], ["fermat", "pollard_rho"], ["balanced"], 12.0, 1)
    assert "✅ 0.01 s" in report
    assert "⏱️ >12.00s" in report


def test_wheel_build_and_constants() -> None:
    from algorithms.trial_division import WHEEL_SIZE, _build_wheel

    assert WHEEL_SIZE == 510510
    assert _build_wheel(()) == (2, (1,), 1)
    first, steps, modulus = _build_wheel((2, 3))
    assert (first, modulus, sum(steps)) == (5, 6, 6)


def test_trial_division_wheel_2310_vs_9699690_cost_and_gain() -> None:
    import algorithms.trial_division as td

    first_2310, steps_2310, mod_2310 = td._build_wheel(td.WHEEL_PRIMES_2310)
    first_big, steps_big, mod_big = td._build_wheel(td.WHEEL_PRIMES_9699690)
    assert mod_2310 == 2310 and len(steps_2310) == 479
    assert mod_big == 9699690 and len(steps_big) == 1_658_879

    def count_candidates(first: int, steps: tuple[int, ...], limit: int) -> int:
        d = first
        count = 1
        while True:
            for step in steps:
                d += step
                count += 1
                if d > limit:
                    return count - 1

    assert count_candidates(first_2310, steps_2310, 100_000) == 20_735
    assert count_candidates(first_big, steps_big, 100_000) == 17_102

    doc = td.__doc__ or ""
    assert "2310" in doc and "510510" in doc and "9699690" in doc
    assert "Decision" in doc and "620.6 ms" in doc
    custom = td.TrialDivisionFactorizer(td.WHEEL_PRIMES_2310)
    for n in (15, 49, 101 * 103, 1009 * 1013):
        res = custom.factor(n)
        assert res is not None and verify_factors(n, res)
    assert custom.factor(101) is None
    with pytest.raises(ValueError):
        td.TrialDivisionFactorizer(())


def test_report_language_english_and_german_default() -> None:
    failed = CaseResult(
        algorithm="fermat",
        category="baseline",
        profile="balanced",
        bits=32,
        sample_index=1,
        n="15",
        status="failed",
        elapsed_sec=0.01,
        error="Invalid result",
    )
    args = ([failed], [32], ["fermat"], ["balanced"], 15.0, 1)
    german = build_markdown_report(*args)
    assert "## ❌ Fehlgeschlagene Fälle" in german
    assert "| Algorithm | Profil | Bits | Sample | N | Status | Error |" in german
    assert "## 📊 Profil: `balanced`" in german
    assert "Legende:" in german
    english = build_markdown_report(*args, lang="en")
    assert "## ❌ Failed Cases" in english
    assert "| Algorithm | Profile | Bits | Sample | N | Status | Error |" in english
    assert "## 📊 Profile: `balanced`" in english
    assert "Legend:" in english
    assert "Fehlgeschlagene Fälle" not in english
    assert "Profil:" not in english
    assert "Legende:" not in english
    with pytest.raises(ValueError):
        build_markdown_report(*args, lang="fr")


def test_cli_lang_english_and_invalid_value(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--quiet",
            "--lang",
            "en",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["lang"] == "en"
    summary = (tmp_path / "summary.md").read_text()
    assert "Legend:" in summary and "Profile:" in summary
    assert "Legende:" not in summary
    monkeypatch.setattr(sys, "argv", ["runner", "--lang", "fr"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert "--lang" in capsys.readouterr().err


def test_cli_color_flag_and_auto_tty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("NO_COLOR", raising=False)
    base = [
        "runner",
        "--bits",
        "32",
        "--algorithms",
        "fermat",
        "--samples",
        "1",
        "--timeout",
        "5",
    ]
    monkeypatch.setattr(sys, "argv", [*base, "--color", "always", "--output-dir", str(tmp_path / "always")])
    main()
    assert "\033[32m" in capsys.readouterr().out

    monkeypatch.setattr(sys, "argv", [*base, "--color", "never", "--output-dir", str(tmp_path / "never")])
    main()
    assert "\033[" not in capsys.readouterr().out

    monkeypatch.setattr(sys, "argv", [*base, "--output-dir", str(tmp_path / "auto")])
    main()
    assert "\033[" not in capsys.readouterr().out
    assert runner_mod._color_enabled("never") is False
    assert runner_mod._color_enabled("always") is True

    class FakeTerminal:
        def isatty(self) -> bool:
            return True

    monkeypatch.setattr(runner_mod.sys, "stdout", FakeTerminal())
    assert runner_mod._color_enabled("auto") is True
    monkeypatch.setenv("NO_COLOR", "1")
    assert runner_mod._color_enabled("auto") is False
    monkeypatch.setattr(sys, "argv", ["runner", "--color", "rainbow"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2


def test_verify_factors_targeted_mutants_are_killed() -> None:
    assert verify_factors(15, (3, 5)) is True
    mutants = {
        "no_lower_bound": (
            lambda n, r: r is not None and len(r) == 2 and all(isinstance(x, int) for x in r) and r[0] * r[1] == n,
            (15, (-3, -5)),
        ),
        "no_product_check": (
            lambda n, r: (
                r is not None and len(r) == 2 and all(isinstance(x, int) for x in r) and 1 < r[0] < n and 1 < r[1] < n
            ),
            (15, (3, 6)),
        ),
        "no_int_check": (
            lambda n, r: r is not None and len(r) == 2 and 1 < r[0] < n and 1 < r[1] < n and r[0] * r[1] == n,
            (15, (3.0, 5.0)),
        ),
        "no_length_check": (
            lambda n, r: (
                r is not None
                and len(r) >= 2
                and all(isinstance(x, int) for x in r[:2])
                and 1 < r[0] < n
                and 1 < r[1] < n
                and r[0] * r[1] == n
            ),
            (15, (3, 5, 1)),
        ),
    }
    for name, (mutant, witness) in mutants.items():
        n, result = witness
        assert verify_factors(n, result) is False, name
        assert mutant(n, result) is True, f"mutant {name} was not killed"


def test_trial_division_first_candidate_and_full_wheel_block() -> None:
    from benchmarks.dataset import _next_prime

    algo = ALGORITHMS["trial_division"]
    assert algo.factor(19 * 101) == (19, 101)
    p = _next_prime(510_530)
    q = _next_prime(p + 2)
    n = p * q
    res = algo.factor(n)
    assert res is not None and verify_factors(n, res)


def test_hybrid_idea_covers_square_pm1_and_rho_branches() -> None:
    algo = ALGORITHMS["idea_hybrid_v1"]
    for n in (101 * 101, 101 * 10007, 503 * 10007):
        res = algo.factor(n)
        assert res is not None and verify_factors(n, res)


def test_fermat_and_rho_on_edges() -> None:
    fermat = ALGORITHMS["fermat"]
    assert fermat.factor(49) == (7, 7) and fermat.factor(121) == (11, 11)
    rho = ALGORITHMS["pollard_rho"]
    for prime in (5, 101, 7919, 1000003):
        assert rho.factor(prime) is None


def test_verify_factors_shapes() -> None:
    assert verify_factors(15, (3, 5)) and verify_factors(15, [3, 5])
    assert not verify_factors(15, (3, 5, 1))
    assert not verify_factors(15, (True, 15))
    assert not verify_factors(15, None)


def test_close_primes_profile_keeps_gap() -> None:
    rng = random.Random(9)
    case = generate_semiprime(bits=32, rng=rng, profile="close_primes")
    assert case.q > case.p and case.q - case.p >= 2
    assert is_probable_prime(case.p) and is_probable_prime(case.q)


def test_profile_all_order_and_seed_variation() -> None:
    suite = generate_suite([32], samples=1, profile="all", seed=3)
    assert [c.profile for c in suite] == ["balanced", "close_primes", "smooth", "unbalanced"]
    a = generate_suite([32], samples=1, profile="balanced", seed=1)
    b = generate_suite([32], samples=1, profile="balanced", seed=2)
    assert a[0].n != b[0].n


def test_unbalanced_profile_generates_small_and_large_factor() -> None:
    rng = random.Random("unbalanced")
    for bits in (32, 40, 48):
        case = generate_semiprime(bits=bits, rng=rng, profile="unbalanced")
        assert case.n.bit_length() == bits and case.p * case.q == case.n
        assert case.p.bit_length() == max(2, bits // 3)
        assert case.q.bit_length() == bits - case.p.bit_length()
        assert is_probable_prime(case.p) and is_probable_prime(case.q)
    suite = generate_suite([32], samples=1, profile="all", seed=5)
    assert any(c.profile == "unbalanced" for c in suite)


def test_pollard_p1_tries_multiple_bases() -> None:
    from algorithms.pollard_p1 import _BASES, _p1_stage, _small_primes

    assert len(_BASES) >= 3 and 2 in _BASES
    n = 7 * 59393
    primes = _small_primes(2_000)
    assert _p1_stage(n, 2, 2_000, primes) is None
    assert _p1_stage(n, 3, 2_000, primes) == 7
    res = ALGORITHMS["pollard_p1"].factor(n)
    assert res is not None and verify_factors(n, res)


def test_williams_p1_tries_multiple_seeds() -> None:
    from algorithms.williams_p_plus_1 import _SEED_VALUES, _small_primes, _williams_stage

    assert len(_SEED_VALUES) >= 5 and 3 in _SEED_VALUES
    n = 32717 * 139091
    assert any(_williams_stage(n, seed, 2_000, _small_primes(2_000)) is not None for seed in _SEED_VALUES)
    res = ALGORITHMS["williams_p1"].factor(n)
    assert res is not None and verify_factors(n, res)


def test_pollard_rho_batch_size_configurable_across_sizes() -> None:
    import algorithms.pollard_rho as rho_mod

    assert rho_mod.DEFAULT_BATCH_SIZE == 128
    assert ALGORITHMS["pollard_rho"].batch_size == rho_mod.DEFAULT_BATCH_SIZE  # type: ignore[attr-defined]
    for bad in (0, -1, 1.5, True):
        with pytest.raises(ValueError):
            rho_mod.PollardRhoFactorizer(batch_size=bad)  # type: ignore[arg-type]
    rng = random.Random(6006)
    case = generate_semiprime(bits=36, rng=rng, profile="balanced")
    for batch_size in (1, 16, 64, 128, 256, 512):
        result = rho_mod.PollardRhoFactorizer(batch_size=batch_size).factor(case.n)
        assert result is not None and verify_factors(case.n, result)
    doc = rho_mod.__doc__ or ""
    assert "DEFAULT_BATCH_SIZE = 128" in doc and "batch size" in doc.lower()


def test_williams_p1_failure_causes_documented_and_covered() -> None:
    import algorithms.williams_p_plus_1 as wpp_mod

    doc = wpp_mod.__doc__ or ""
    assert "gcd" in doc and "n" in doc
    assert "60000" in doc and "smooth" in doc
    n = 101 * 103
    # Both factors have smooth p+1 (and a smooth fallback p-1): all seeds hit gcd == n.
    assert ALGORITHMS["williams_p1"].factor(n) is None
    primes = wpp_mod._small_primes(2_000)
    assert all(wpp_mod._williams_stage(n, seed, 2_000, primes) is None for seed in wpp_mod._SEED_VALUES)
    # Bound too small to reach the needed prime powers: no seed succeeds.
    small_primes = wpp_mod._small_primes(2)
    assert all(wpp_mod._williams_stage(n, seed, 2, small_primes) is None for seed in wpp_mod._SEED_VALUES)
    assert wpp_mod._BOUNDS == (2_000, 15_000, 60_000)


def test_pollard_p1_failure_causes_documented_and_covered() -> None:
    import algorithms.pollard_p1 as p1_mod

    doc = p1_mod.__doc__ or ""
    assert "gcd" in doc and "smooth" in doc
    assert "500000" in doc and "n" in doc
    n = 101 * 103
    # p - 1 = 2^2 * 5^2 and q - 1 = 2 * 3 * 17 are both smooth under the first
    # bound, so every base ends with gcd == n and the method returns None.
    assert ALGORITHMS["pollard_p1"].factor(n) is None
    primes = p1_mod._small_primes(2_000)
    assert all(p1_mod._p1_stage(n, base, 2_000, primes) is None for base in p1_mod._BASES)
    small_primes = p1_mod._small_primes(2)
    assert p1_mod._p1_stage(n, 2, 2, small_primes) is None
    assert p1_mod._BOUNDS == (2_000, 20_000, 100_000, 500_000)


def test_load_cached_suite_rejects_invalid_payloads(tmp_path: Path) -> None:
    import benchmarks.dataset as dataset_mod

    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    key = "abc123"
    path = cache_dir / f"suite-{key}.json"
    assert dataset_mod.load_cached_suite(cache_dir, "missing") is None

    def write(payload: object) -> None:
        path.write_text(json.dumps(payload), encoding="utf-8")

    write({"version": dataset_mod.CACHE_VERSION, "key": key, "cases": "nope"})
    assert dataset_mod.load_cached_suite(cache_dir, key) is None
    write(
        {
            "version": dataset_mod.CACHE_VERSION,
            "key": key,
            "cases": [{"bits": 16, "profile": "balanced", "sample_index": 1, "n": 15, "p": 3}],
        }
    )
    assert dataset_mod.load_cached_suite(cache_dir, key) is None
    write(
        {
            "version": dataset_mod.CACHE_VERSION,
            "key": key,
            "cases": [{"bits": 16, "profile": "balanced", "sample_index": 1, "n": 16, "p": 3, "q": 5}],
        }
    )
    assert dataset_mod.load_cached_suite(cache_dir, key) is None
    write({"version": dataset_mod.CACHE_VERSION + 1, "key": key, "cases": []})
    assert dataset_mod.load_cached_suite(cache_dir, key) is None
    assert dataset_mod.load_cached_suite(cache_dir, key) is None
    assert dataset_mod.is_probable_prime(1009) is True
    with pytest.raises(ValueError):
        dataset_mod._random_prime(1, random.Random(1))


def test_generate_suite_cache_roundtrip_and_keys(tmp_path: Path) -> None:
    import benchmarks.dataset as dataset_mod

    cache_dir = tmp_path / "cache"
    first = generate_suite([32, 40], samples=2, profile="balanced", seed=7, cache_dir=cache_dir)
    files = sorted(cache_dir.glob("suite-*.json"))
    assert len(files) == 1
    payload = json.loads(files[0].read_text(encoding="utf-8"))
    assert payload["version"] == dataset_mod.CACHE_VERSION
    assert len(payload["cases"]) == 4

    def fail_generate(*args, **kwargs):
        raise AssertionError("cache hit must not regenerate cases")

    original = dataset_mod.generate_semiprime
    dataset_mod.generate_semiprime = fail_generate
    try:
        second = generate_suite([40, 32], samples=2, profile="balanced", seed=7, cache_dir=cache_dir)
        assert second == first
        # A different seed uses a different key and generates new cases.
        dataset_mod.generate_semiprime = original
        other = generate_suite([32, 40], samples=2, profile="balanced", seed=8, cache_dir=cache_dir)
        assert other != first
        assert len(list(cache_dir.glob("suite-*.json"))) == 2
        # A corrupt cache file is ignored and replaced.
        files[0].write_text("{broken", encoding="utf-8")
        regenerated = generate_suite([32, 40], samples=2, profile="balanced", seed=7, cache_dir=cache_dir)
        assert regenerated == first
        assert json.loads(files[0].read_text(encoding="utf-8"))["key"] == payload["key"]
    finally:
        dataset_mod.generate_semiprime = original


def test_cli_dataset_cache_reuses_generated_suite(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import benchmarks.dataset as dataset_mod

    cache_dir = tmp_path / "suite-cache"
    base = [
        "runner",
        "--bits",
        "32",
        "--algorithms",
        "fermat",
        "--samples",
        "1",
        "--timeout",
        "5",
        "--quiet",
        "--dataset-cache",
        str(cache_dir),
    ]
    monkeypatch.setattr(sys, "argv", [*base, "--output-dir", str(tmp_path / "first")])
    main()
    assert len(list(cache_dir.glob("suite-*.json"))) == 1
    first_data = json.loads((tmp_path / "first" / "latest.json").read_text())
    assert first_data["config"]["dataset_cache"] == str(cache_dir)

    def fail_generate(*args, **kwargs):
        raise AssertionError("second CLI run must reuse the cached suite")

    monkeypatch.setattr(dataset_mod, "generate_semiprime", fail_generate)
    monkeypatch.setattr(sys, "argv", [*base, "--output-dir", str(tmp_path / "second")])
    main()
    second_data = json.loads((tmp_path / "second" / "latest.json").read_text())
    assert second_data["results"][0]["n"] == first_data["results"][0]["n"]
    assert second_data["results"][0]["status"] == "ok"


def test_cli_accepts_unbalanced_profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "trial_division",
            "--profile",
            "unbalanced",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["profile"] == "unbalanced"
    row = data["results"][0]
    assert row["profile"] == "unbalanced" and row["status"] == "ok"
    p, q = map(int, row["factors"])
    assert p * q == int(row["n"])
    assert min(p.bit_length(), q.bit_length()) == 10


def test_large_bits_keep_exact_length() -> None:
    suite = generate_suite([128, 144], samples=1, profile="balanced", seed=7)
    assert [c.n.bit_length() for c in suite] == [128, 144]


def test_demo_2048_fixture_values() -> None:
    path = Path(__file__).parents[1] / "benchmarks" / "demo_2048.txt"
    numbers = [int(line) for line in path.read_text().splitlines() if line.strip()]
    assert len(numbers) == 3
    for n in numbers:
        assert n.bit_length() == 2048
        res = ALGORITHMS["fermat"].factor(n)
        assert res is not None and verify_factors(n, res)
        assert all(is_probable_prime(p) and p.bit_length() == 1024 for p in res)


@pytest.mark.parametrize("algo_name", sorted(ALGORITHMS.keys()))
def test_algorithms_handle_primes(algo_name: str) -> None:
    algo = ALGORITHMS[algo_name]
    for prime in (5, 101, 7919, 1000003):
        assert algo.factor(prime) is None


def test_fermat_lehman_idea_factors_and_edges() -> None:
    from algorithms.fermat_lehman import FermatLehmanIdea

    algo = ALGORITHMS["idea_fermat_lehman"]
    assert isinstance(algo, FermatLehmanIdea) and algo.category == "idea"
    assert algo.factor(1) is None and algo.factor(3) is None
    assert algo.factor(4) == (2, 2)
    for n in (15, 77, 49, 101 * 103):
        res = algo.factor(n)
        assert res is not None and verify_factors(n, res)
    for prime in (5, 101, 7919, 1000003):
        assert algo.factor(prime) is None
    rng = random.Random(8)
    for _ in range(3):
        case = generate_semiprime(bits=32, rng=rng, profile="balanced")
        res = algo.factor(case.n)
        assert res is not None and verify_factors(case.n, res)


@pytest.mark.skipif("fork" not in mp.get_all_start_methods(), reason="fork context required")
def test_worker_traceback_is_optional_in_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:

    def boom(n):
        raise RuntimeError("boom-test")

    monkeypatch.setattr(ALGORITHMS["fermat"], "factor", boom)
    base = [
        "runner",
        "--bits",
        "32",
        "--algorithms",
        "fermat",
        "--samples",
        "1",
        "--timeout",
        "5",
        "--quiet",
    ]
    with_tb = tmp_path / "with_tb"
    monkeypatch.setattr(sys, "argv", [*base, "--worker-traceback", "--output-dir", str(with_tb)])
    main()
    data = json.loads((with_tb / "latest.json").read_text())
    assert data["config"]["worker_traceback"] is True
    error = data["results"][0]["error"]
    assert "Traceback (most recent call last)" in error and "RuntimeError: boom-test" in error

    without_tb = tmp_path / "without_tb"
    monkeypatch.setattr(sys, "argv", [*base, "--output-dir", str(without_tb)])
    main()
    data = json.loads((without_tb / "latest.json").read_text())
    assert data["config"]["worker_traceback"] is False
    error = data["results"][0]["error"]
    assert "Traceback" not in error and error == "RuntimeError: boom-test"


def test_markdown_report_names_profile_column_clearly() -> None:
    failed = CaseResult(
        algorithm="fermat",
        category="baseline",
        profile="balanced",
        bits=32,
        sample_index=1,
        n="15",
        status="failed",
        elapsed_sec=0.01,
        error="Invalid result",
    )
    report = build_markdown_report([failed], [32], ["fermat"], ["balanced"], 15.0, 1)
    assert "| Algorithm | Profil | Bits | Sample | N | Status | Error |" in report
    assert "## 📊 Profil: `balanced`" in report


def test_algorithm_registry_coverage_against_unknown_names() -> None:
    assert [algo.name for algo in get_algorithms("all")] == list(ALGORITHMS)
    for name, algo in ALGORITHMS.items():
        assert get_algorithms(name) == [algo]
    for bad in ("unknown", "FERMAT", "fermat_v2", "idea_missing", "fermat,unknown"):
        with pytest.raises(ValueError) as excinfo:
            get_algorithms(bad)
        message = str(excinfo.value)
        unknown = bad.split(",")[-1]
        assert f"'{unknown}'" in message
        for name in ALGORITHMS:
            assert name in message


def test_ctrl_c_in_interactive_wait_exits_cleanly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:

    def interrupt():
        raise KeyboardInterrupt

    monkeypatch.setattr("builtins.input", interrupt)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--demo-2048",
            "--samples",
            "1",
            "--interactive",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    assert (tmp_path / "latest.json").exists()
    assert runner_mod._WORKER is None


def test_cli_verbose_logs_debug_details(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--verbose",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    out = capsys.readouterr().out
    assert "Resolved algorithms: fermat" in out
    assert "Prepared 1 cases" in out
    assert "Started isolated worker" in out
    assert "Wrote latest.json and summary.md" in out
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["config"]["verbose"] is True


def test_cli_quiet_and_verbose_are_mutually_exclusive(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--quiet", "--verbose"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert "not allowed" in capsys.readouterr().err


def test_worker_server_mode_reuses_worker_and_recovers_from_timeout() -> None:
    hard = generate_semiprime(bits=72, rng=random.Random(11), profile="balanced")
    requests = [
        json.dumps({"id": "first", "n": 10403, "algorithms": ["fermat", "pollard_rho"], "timeout": 5}),
        json.dumps({"id": "second", "n": 10403, "algorithms": "fermat", "timeout": 5}),
        json.dumps({"id": "slow", "n": hard.n, "algorithms": ["trial_division"], "timeout": 0.05}),
        json.dumps({"id": "third", "n": 10403, "algorithms": ["fermat"], "timeout": 5}),
        "not json",
        json.dumps({"id": "bad-algo", "n": 10403, "algorithms": ["missing_algo"], "timeout": 5}),
        json.dumps({"id": "bad-timeout", "n": 10403, "timeout": 0}),
    ]
    proc = subprocess.run(
        [sys.executable, "-m", "benchmarks.runner", "--worker"],
        input="\n".join(requests) + "\n",
        capture_output=True,
        text=True,
        cwd=Path(__file__).parents[1],
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    responses = [json.loads(line) for line in proc.stdout.splitlines()]
    assert len(responses) == len(requests)
    first, second, slow, third, bad_json, bad_algo, bad_timeout = responses

    assert first["id"] == "first" and first["ok"] is True
    by_algo = {row["algorithm"]: row for row in first["results"]}
    assert by_algo["fermat"]["status"] == "ok" and by_algo["fermat"]["factors"] == ["101", "103"]
    assert by_algo["pollard_rho"]["status"] == "ok"
    assert second["ok"] is True and second["worker_pid"] == first["worker_pid"]
    assert second["worker_restarts"] == 0

    assert slow["ok"] is True and slow["results"][0]["status"] == "timeout"
    assert slow["worker_restarts"] >= 1
    assert third["ok"] is True and third["worker_pid"] is not None
    assert third["worker_pid"] != first["worker_pid"]

    assert bad_json["ok"] is False and bad_json["id"] is None and "JSON" in bad_json["error"]
    assert bad_algo["ok"] is False and "missing_algo" in bad_algo["error"]
    assert bad_timeout["ok"] is False and "timeout" in bad_timeout["error"]


def test_worker_mode_rejects_demo_flags(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--worker", "--demo-2048"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert "--worker" in capsys.readouterr().err


def test_ctrl_c_during_run_stops_worker_and_exits_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:

    def interrupt(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(runner_mod, "_run_cases", interrupt)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--quiet",
            "--output-dir",
            str(tmp_path),
        ],
    )
    main()
    assert "Aborted" in capsys.readouterr().err
    assert runner_mod._WORKER is None


def test_is_probable_prime_uses_small_prime_sieve(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import benchmarks.dataset as dataset_mod

    assert dataset_mod._SIEVE_PRIMES[:5] == (2, 3, 5, 7, 11)
    assert dataset_mod._SIEVE_PRIMES[-1] <= 1000 and 997 in dataset_mod._SIEVE_PRIMES
    assert dataset_mod._sieve_primes(30) == (2, 3, 5, 7, 11, 13, 17, 19, 23, 29)
    assert dataset_mod._sieve_primes(1) == ()

    def fail_pow(*args, **kwargs):
        raise AssertionError("sieve must reject this number before Miller-Rabin")

    monkeypatch.setattr(dataset_mod, "pow", fail_pow, raising=False)
    assert dataset_mod.is_probable_prime(991 * 1009) is False
    assert dataset_mod.is_probable_prime(997) is True


def test_miller_rabin_bases_documented_for_64bit_and_larger() -> None:
    import benchmarks.dataset as dataset_mod

    assert dataset_mod._MR_BASES == (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
    doc = dataset_mod.is_probable_prime.__doc__ or ""
    assert "3,317,044,064,679,887,385,961,981" in doc
    assert "strong probable-prime" in doc and "> 64-bit" in doc
    # Strong pseudoprime to bases 2..37; base 41 must reject it.
    assert dataset_mod.is_probable_prime(318_665_857_834_031_151_167_461) is False
    assert dataset_mod.is_probable_prime((1 << 127) - 1) is True
    assert dataset_mod.is_probable_prime((1 << 128) - 1) is False
    rng = random.Random(87)
    case = generate_semiprime(bits=128, rng=rng, profile="balanced")
    assert dataset_mod.is_probable_prime(case.n) is False


def test_worker_restart_leaves_no_child_process() -> None:
    runner_mod._shutdown_worker()
    rng = random.Random(130)
    case = generate_semiprime(bits=32, rng=rng, profile="balanced")
    hard = generate_semiprime(bits=72, rng=rng, profile="balanced")
    try:
        assert run_single_case("pollard_rho", "baseline", case, timeout=5).status == "ok"
        assert runner_mod._WORKER is not None
        old_pid = runner_mod._WORKER._proc.pid
        assert run_single_case("trial_division", "baseline", hard, timeout=0.05).status == "timeout"
        assert not _pid_alive(old_pid) and runner_mod._WORKER is None
        assert run_single_case("pollard_rho", "baseline", case, timeout=5).status == "ok"
        assert runner_mod._WORKER is not None
        new_pid = runner_mod._WORKER._proc.pid
        assert new_pid != old_pid and _pid_alive(new_pid)
        live = [proc.pid for proc in mp.active_children() if proc.is_alive()]
        assert live == [new_pid]
    finally:
        runner_mod._shutdown_worker()
    assert not any(proc.is_alive() for proc in mp.active_children())


def test_quadratic_sieve_block_growth_and_stats() -> None:
    import algorithms.quadratic_sieve as qs_mod

    assert qs_mod._next_block_size(2048, False, 65536) == 4096
    assert qs_mod._next_block_size(32768, False, 65536) == 65536
    assert qs_mod._next_block_size(65536, False, 65536) == 65536
    assert qs_mod._next_block_size(2048, True, 65536) == 2048
    algorithm = ALGORITHMS["quadratic_sieve"]
    assert isinstance(algorithm, qs_mod.QuadraticSieveFactorizer)
    rng = random.Random(11)
    case = generate_semiprime(bits=32, rng=rng, profile="balanced")
    res = algorithm.factor(case.n)
    assert res is not None and verify_factors(case.n, res)
    stats = algorithm.last_stats
    assert stats["initial_sieve_interval"] >= qs_mod.QuadraticSieveFactorizer.INITIAL_BLOCK_SIZE
    assert stats["largest_sieve_interval"] >= stats["initial_sieve_interval"]
    assert stats["largest_sieve_interval"] <= qs_mod.QuadraticSieveFactorizer.MAX_BLOCK_SIZE
    assert stats["intervals_sieved"] >= 1
    assert stats["relations_found"] >= 1
    assert stats["gf2_xor_ops"] >= 1
    assert 0 < stats["estimated_peak_memory_bytes"] <= qs_mod.QuadraticSieveFactorizer.MEMORY_LIMIT_BYTES


def test_quadratic_sieve_gf2_bitpacked_dependency() -> None:
    from algorithms.quadratic_sieve import _gf2_insert

    pivots: dict[int, tuple[int, int]] = {}
    dep, xors = _gf2_insert(pivots, 0b11, 0b001)
    assert dep is None and xors == 0
    dep, _ = _gf2_insert(pivots, 0b101, 0b010)
    assert dep is None
    dep, xors = _gf2_insert(pivots, 0b110, 0b100)
    assert dep == 0b111 and xors == 2
    assert all(isinstance(pm, int) and isinstance(cm, int) for pm, cm in pivots.values())


def test_quadratic_sieve_memory_and_relation_limits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import algorithms.quadratic_sieve as qs_mod
    from algorithms.quadratic_sieve import QuadraticSieveFactorizer

    rng = random.Random(109)
    case = generate_semiprime(bits=40, rng=rng, profile="balanced")
    limit = QuadraticSieveFactorizer.MEMORY_LIMIT_BYTES
    real_estimate = qs_mod._estimate_memory_bytes
    monkeypatch.setattr(qs_mod, "_estimate_memory_bytes", lambda *args: limit + 1)
    memory_limited = QuadraticSieveFactorizer()
    assert memory_limited.factor(case.n) is None
    assert memory_limited.last_stats["estimated_peak_memory_bytes"] > limit
    assert memory_limited.last_stats["intervals_sieved"] == 0

    monkeypatch.setattr(qs_mod, "_estimate_memory_bytes", real_estimate)
    monkeypatch.setattr(QuadraticSieveFactorizer, "MAX_RELATIONS", 0)
    relation_limited = QuadraticSieveFactorizer()
    assert relation_limited.factor(case.n) is None
    assert relation_limited.last_stats["relations_found"] == 0
