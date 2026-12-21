from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

import benchmarks.runner as runner_mod
from benchmarks.dataset import PROFILES
from benchmarks.reporting import (
    CaseResult,
    _shorten_error,
    _status_counts,
    build_csv,
    build_markdown_report,
)
from benchmarks.runner import PRESETS, main


def _ok_result(algorithm: str, category: str = "baseline") -> CaseResult:
    return CaseResult(
        algorithm=algorithm,
        category=category,
        profile="balanced",
        bits=32,
        sample_index=1,
        n="10403",
        status="ok",
        elapsed_sec=0.01,
        factors=["101", "103"],
    )


def _failed_result(sample_index: int) -> CaseResult:
    return CaseResult(
        algorithm="fermat",
        category="baseline",
        profile="balanced",
        bits=32,
        sample_index=sample_index,
        n="15",
        status="failed",
        elapsed_sec=0.01,
        error="Invalid result",
    )


def _section(report: str, heading: str) -> str:
    rest = report.split(heading, 1)[1]
    return rest.split("\n## ", 1)[0]


def _run_fermat(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, extra: list[str] | None = None) -> Path:
    argv = [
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
        *(extra or []),
    ]
    monkeypatch.setattr(sys, "argv", argv)
    main()
    return tmp_path


def test_cli_list_profiles_exits_before_measurement(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--list-profiles", "--bits", "32"])
    main()
    out = capsys.readouterr().out
    lines = out.strip().splitlines()
    assert len(lines) == len(PROFILES) == 4
    for profile, description in PROFILES.items():
        assert profile in out and description in out
    assert "Fall " not in out


def test_cli_list_presets_exits_before_measurement(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--list-presets"])
    main()
    out = capsys.readouterr().out
    assert len(out.strip().splitlines()) == len(PRESETS)
    for name, sizes in PRESETS.items():
        assert name in out and ",".join(map(str, sizes)) in out


def test_cli_fail_fast_stops_after_first_timeout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    argv = [
        "runner",
        "--bits",
        "56",
        "--algorithms",
        "trial_division",
        "--samples",
        "1",
        "--timeout",
        "0.02",
        "--quiet",
        "--fail-fast",
        "--output-dir",
        str(tmp_path),
    ]
    monkeypatch.setattr(sys, "argv", argv)
    main()
    data = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    assert data["config"]["fail_fast"] is True
    assert len(data["results"]) == 1
    assert data["results"][0]["status"] == "timeout"


def test_cli_output_dir_expands_user_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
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
            "~/rsa-out",
        ],
    )
    main()
    assert (tmp_path / "rsa-out" / "latest.json").is_file()


def test_cli_output_dir_rejects_existing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    occupied = tmp_path / "occupied"
    occupied.write_text("x", encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv", ["runner", "--bits", "32", "--algorithms", "fermat", "--output-dir", str(occupied)]
    )
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert "output-dir" in capsys.readouterr().err


def test_cli_env_lang_sets_report_language(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RSAKNACKER_LANG", "en")
    _run_fermat(tmp_path, monkeypatch)
    data = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    assert data["config"]["lang"] == "en"
    report = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "Legend: ✅ all samples ok" in report
    assert "Generated: " in report


def test_cli_invalid_env_lang_falls_back_to_german(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RSAKNACKER_LANG", "fr")
    _run_fermat(tmp_path, monkeypatch)
    data = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    assert data["config"]["lang"] == "de"


def test_cli_compare_accepts_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    previous = tmp_path / "previous"
    _run_fermat(previous, monkeypatch)
    current = _run_fermat(tmp_path / "current", monkeypatch, ["--compare", str(previous)])
    data = json.loads((current / "latest.json").read_text(encoding="utf-8"))
    assert data["comparison"] and data["comparison"][0]["algorithm"] == "fermat"


def test_cli_warns_when_jobs_combined_with_no_isolation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _run_fermat(tmp_path, monkeypatch, ["--jobs", "2", "--no-isolation"])
    err = capsys.readouterr().err
    assert "--jobs is ignored with --no-isolation" in err


def test_cli_rejects_non_positive_report_limits(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for flag in ("--max-failed-rows", "--leaderboard-top"):
        monkeypatch.setattr(sys, "argv", ["runner", flag, "0"])
        with pytest.raises(SystemExit) as excinfo:
            main()
        assert excinfo.value.code == 2
        assert flag in capsys.readouterr().err


def test_cli_dry_run_writes_no_result_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "dry"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat",
            "--dry-run",
            "--output-dir",
            str(out),
        ],
    )
    main()
    assert not out.exists()
    assert not (out / "latest.json").exists()


def test_cli_worker_rejects_dry_run(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--worker", "--dry-run"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 2
    assert "--worker" in capsys.readouterr().err


def test_cli_json_contains_status_counts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _run_fermat(tmp_path, monkeypatch)
    data = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    assert data["status_counts"] == {"ok": 1, "timeout": 0, "failed": 0, "error": 0}


def test_report_uses_generated_at_in_header_and_footer() -> None:
    stamp = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
    report = build_markdown_report([], [32], ["fermat"], ["balanced"], 15.0, 1, generated_at=stamp)
    assert "- **Timestamp (UTC):** 2026-01-02 03:04:05 UTC" in report
    assert "Erzeugt: 2026-01-02 03:04:05 UTC" in report
    english = build_markdown_report(
        [], [32], ["fermat"], ["balanced"], 15.0, 1, lang="en", generated_at=datetime(2026, 1, 2, 3, 4, 5)
    )
    assert "Generated: 2026-01-02 03:04:05 UTC" in english


def test_report_truncates_failed_cases_with_hint() -> None:
    failed = [_failed_result(index) for index in (1, 2, 3)]
    report = build_markdown_report(failed, [32], ["fermat"], ["balanced"], 15.0, 1, max_failed_rows=1)
    section = _section(report, "## ❌ Fehlgeschlagene Fälle")
    assert "| `fermat` | `balanced` | 32-bit | #1" in section
    assert "#2" not in section
    assert "2 weitere fehlgeschlagene Fälle" in section


def test_report_limits_leaderboard_rows() -> None:
    report = build_markdown_report([], [32], ["fermat", "pollard_rho"], ["balanced"], 15.0, 1, leaderboard_limit=1)
    section = _section(report, "## 🏆 Algorithm Leaderboard")
    assert "| #1 |" in section
    assert "| #2 |" not in section


def test_cli_json_only_writes_only_json_and_optional_csv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _run_fermat(tmp_path, monkeypatch, ["--json-only", "--csv"])
    path = tmp_path / "latest.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["config"]["json_only"] is True
    assert (tmp_path / "results.csv").is_file()
    assert not (tmp_path / "summary.md").exists()


def test_cli_max_failed_rows_and_leaderboard_top(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "--bits",
            "32",
            "--algorithms",
            "fermat,pollard_rho",
            "--samples",
            "1",
            "--timeout",
            "5",
            "--quiet",
            "--max-failed-rows",
            "3",
            "--leaderboard-top",
            "1",
            "--output-dir",
            str(out),
        ],
    )
    main()
    data = json.loads((out / "latest.json").read_text(encoding="utf-8"))
    assert data["config"]["max_failed_rows"] == 3
    assert data["config"]["leaderboard_top"] == 1
    report = (out / "summary.md").read_text(encoding="utf-8")
    section = _section(report, "## 🏆 Algorithm Leaderboard")
    assert "| #1 |" in section and "| #2 |" not in section


def test_build_csv_writes_header_without_results() -> None:
    text = build_csv([])
    lines = text.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("algorithm,category,profile,bits,sample_index,run_index,")


def test_status_counts_fills_missing_statuses_with_zero() -> None:
    results = [_ok_result("fermat"), _failed_result(1)]
    assert _status_counts(results) == {"ok": 1, "timeout": 0, "failed": 1, "error": 0}
    assert _status_counts([]) == {"ok": 0, "timeout": 0, "failed": 0, "error": 0}


def test_shorten_error_shortens_long_numbers() -> None:
    long_number = "123456789012345678901234567890"
    shortened = _shorten_error(f"bad value {long_number} found")
    assert long_number not in shortened
    assert "12345678...34567890" in shortened


def test_report_timeout_cell_format() -> None:
    timeout = CaseResult(
        algorithm="fermat",
        category="baseline",
        profile="balanced",
        bits=32,
        sample_index=1,
        n="10403",
        status="timeout",
        elapsed_sec=15.0,
    )
    report = build_markdown_report([timeout], [32], ["fermat"], ["balanced"], 15.0, 1)
    assert "⏱️ >15.00s (1 timeout)" in report


def test_report_leaderboard_shows_badges_for_both_categories() -> None:
    results = [_ok_result("fermat"), _ok_result("idea_fermat_lehman", category="idea")]
    report = build_markdown_report(results, [32], ["fermat", "idea_fermat_lehman"], ["balanced"], 15.0, 1)
    section = _section(report, "## 🏆 Algorithm Leaderboard")
    assert "📏 BASE" in section and "🧪 IDEA" in section


def test_report_ends_with_single_newline() -> None:
    report = build_markdown_report([_ok_result("fermat")], [32], ["fermat"], ["balanced"], 15.0, 1)
    assert report.endswith("\n")
    assert not report.endswith("\n\n")


def test_cli_help_lists_new_flags(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["runner", "--help"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 0
    out = capsys.readouterr().out
    for flag in (
        "--list-profiles",
        "--list-presets",
        "--fail-fast",
        "--json-only",
        "--max-failed-rows",
        "--leaderboard-top",
    ):
        assert flag in out
    assert "RSAKNACKER_LANG" in out


def test_runner_config_records_new_flags(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _run_fermat(tmp_path, monkeypatch, ["--fail-fast", "--max-failed-rows", "4", "--leaderboard-top", "2"])
    data = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    config = data["config"]
    assert config["fail_fast"] is True
    assert config["json_only"] is False
    assert config["max_failed_rows"] == 4
    assert config["leaderboard_top"] == 2
    assert data["schema_version"] == runner_mod.JSON_SCHEMA_VERSION
