from __future__ import annotations

import json
from pathlib import Path

import pytest

from benchmarks.benchmark_diff import COMMENT_MARKER, find_regressions, format_markdown, main
from benchmarks.compare_runs import compare_runs, summarize


def _run(rows: list[dict[str, object]]) -> dict[str, object]:
    return {"results": rows}


def _row(algorithm: str, elapsed: float, status: str = "ok", bits: int = 32) -> dict[str, object]:
    return {
        "algorithm": algorithm,
        "profile": "balanced",
        "bits": bits,
        "status": status,
        "elapsed_sec": elapsed,
    }


def test_find_regressions_detects_slowdown_and_status_regression() -> None:
    previous = _run(
        [
            _row("fermat", 0.02),
            _row("pollard_rho", 0.01),
            _row("trial_division", 0.001),
        ]
    )
    current = _run(
        [
            _row("fermat", 0.06),
            _row("pollard_rho", 10.0, "timeout"),
            _row("trial_division", 2.0),
        ]
    )
    rows = compare_runs(previous, current)
    regressions = find_regressions(rows, threshold=2.0, min_baseline_sec=0.005)
    by_algo = {item["algorithm"]: item for item in regressions}
    assert set(by_algo) == {"fermat", "pollard_rho"}
    assert by_algo["fermat"]["reason"] == "timing"
    assert by_algo["fermat"]["slowdown"] == 3.0
    assert by_algo["pollard_rho"]["reason"] == "status"
    assert by_algo["pollard_rho"]["slowdown"] is None


def test_find_regressions_threshold_and_faster_cases() -> None:
    previous = _run([_row("fermat", 0.02), _row("pollard_rho", 0.02)])
    current = _run([_row("fermat", 0.03), _row("pollard_rho", 0.01)])
    rows = compare_runs(previous, current)
    assert find_regressions(rows, threshold=2.0) == []
    regressions = find_regressions(rows, threshold=1.4)
    assert [item["algorithm"] for item in regressions] == ["fermat"]


def test_format_markdown_contains_marker_table_and_warning() -> None:
    previous = _run([_row("fermat", 0.02)])
    current = _run([_row("fermat", 0.06)])
    rows = compare_runs(previous, current)
    summary = summarize(rows)
    regressions = find_regressions(rows, threshold=2.0)
    markdown = format_markdown("main", "PR", rows, summary, regressions, threshold=2.0, min_baseline_sec=0.005)
    assert markdown.startswith(COMMENT_MARKER)
    assert "Benchmark diff: `main` -> `PR`" in markdown
    assert "### ⚠️ Regression warnings (1)" in markdown
    assert "3.00x slower" in markdown
    assert "| Algorithm | Profile | Bits | Baseline (s) | Current (s) | Speedup | Delta (s) |" in markdown
    assert "`fermat`" in markdown


def test_main_writes_markdown_github_env_and_warnings(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    previous_path = tmp_path / "previous.json"
    current_path = tmp_path / "current.json"
    previous_path.write_text(json.dumps(_run([_row("fermat", 0.02)])), encoding="utf-8")
    current_path.write_text(json.dumps(_run([_row("fermat", 0.06)])), encoding="utf-8")
    markdown_path = tmp_path / "diff.md"
    env_path = tmp_path / "github-env.txt"
    code = main(
        [
            str(previous_path),
            str(current_path),
            "--markdown",
            str(markdown_path),
            "--github-env",
            str(env_path),
            "--threshold",
            "2.0",
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    assert "::warning title=Benchmark regression::fermat (balanced, 32-bit)" in out
    assert COMMENT_MARKER in markdown_path.read_text(encoding="utf-8")
    env_text = env_path.read_text(encoding="utf-8")
    assert "regressions=1" in env_text and "regression_warning=true" in env_text

    current_path.write_text(json.dumps(_run([_row("fermat", 0.01)])), encoding="utf-8")
    env_path.write_text("", encoding="utf-8")
    code = main(
        [str(previous_path), str(current_path), "--markdown", str(markdown_path), "--github-env", str(env_path)]
    )
    assert code == 0
    assert "::warning" not in capsys.readouterr().out
    env_text = env_path.read_text(encoding="utf-8")
    assert "regressions=0" in env_text and "regression_warning=false" in env_text


def test_main_rejects_invalid_inputs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("not json", encoding="utf-8")
    with pytest.raises(SystemExit) as excinfo:
        main([str(bad), str(bad)])
    assert excinfo.value.code == 2
    assert "could not read run JSON" in capsys.readouterr().err

    good = tmp_path / "good.json"
    good.write_text(json.dumps(_run([])), encoding="utf-8")
    with pytest.raises(SystemExit) as excinfo:
        main([str(good), str(good), "--threshold", "0.5"])
    assert excinfo.value.code == 2
    assert "--threshold" in capsys.readouterr().err
