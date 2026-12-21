from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from benchmarks.compare_runs import (
    build_report,
    compare_runs,
    format_table,
    load_run,
    main,
    summarize,
)


def _row(
    algorithm: str = "fermat",
    profile: str = "balanced",
    bits: int = 32,
    status: str = "ok",
    elapsed_sec: float = 1.0,
) -> dict[str, Any]:
    return {
        "algorithm": algorithm,
        "profile": profile,
        "bits": bits,
        "status": status,
        "elapsed_sec": elapsed_sec,
    }


def _run(*rows: dict[str, Any]) -> dict[str, Any]:
    return {"results": list(rows)}


def test_compare_runs_median_speedup_delta_and_status_diff() -> None:
    previous = _run(
        _row("fermat", "balanced", 32, "ok", 10.0),
        _row("fermat", "balanced", 32, "ok", 14.0),
        _row("pollard_rho", "balanced", 32, "timeout", 5.0),
        _row("fermat", "balanced", 40, "failed", 0.0),
    )
    current = _run(
        _row("fermat", "balanced", 32, "ok", 6.0),
        _row("fermat", "balanced", 32, "ok", 8.0),
        _row("pollard_rho", "balanced", 32, "ok", 1.0),
        _row("only_current", "balanced", 32, "ok", 2.0),
        _row("fermat", "balanced", 40, "failed", 0.0),
    )
    rows = {(row["algorithm"], row["bits"]): row for row in compare_runs(previous, current)}
    fermat = rows[("fermat", 32)]
    assert fermat["previous_median_sec"] == 12.0
    assert fermat["current_median_sec"] == 7.0
    assert fermat["speedup"] == pytest.approx(12.0 / 7.0, abs=1e-6)
    assert fermat["delta_sec"] == -5.0
    assert fermat["status_changed"] is False

    rho = rows[("pollard_rho", 32)]
    assert rho["previous_median_sec"] is None
    assert rho["current_median_sec"] == 1.0
    assert rho["speedup"] is None
    assert rho["status_changed"] is True
    assert rho["previous_statuses"] == {"timeout": 1}
    assert rho["current_statuses"] == {"ok": 1}

    failed = rows[("fermat", 40)]
    assert failed["status_changed"] is False
    assert failed["speedup"] is None

    only_current = rows[("only_current", 32)]
    assert only_current["status_changed"] is True
    assert only_current["previous_statuses"] == {}
    assert summarize(rows.values()) == {
        "keys": 4,
        "comparable": 1,
        "faster": 1,
        "slower": 0,
        "equal": 0,
        "status_changes": 2,
    }


def test_load_run_validation(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    with pytest.raises(ValueError):
        load_run(missing)
    broken = tmp_path / "broken.json"
    broken.write_text("{broken", encoding="utf-8")
    with pytest.raises(ValueError):
        load_run(broken)
    not_list = tmp_path / "not_list.json"
    not_list.write_text(json.dumps({"results": {}}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_run(not_list)
    bad_row = tmp_path / "bad_row.json"
    bad_row.write_text(json.dumps(_run({"algorithm": "fermat"})), encoding="utf-8")
    with pytest.raises(ValueError):
        load_run(bad_row)
    bad_elapsed = tmp_path / "bad_elapsed.json"
    bad_elapsed.write_text(json.dumps(_run({**_row(), "elapsed_sec": True})), encoding="utf-8")
    with pytest.raises(ValueError):
        load_run(bad_elapsed)


def test_build_report_format_table_and_json_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    previous_path = tmp_path / "old.json"
    current_path = tmp_path / "new.json"
    previous_path.write_text(
        json.dumps(
            _run(_row("fermat", "balanced", 32, "ok", 10.0), _row("pollard_rho", "balanced", 32, "timeout", 5.0))
        ),
        encoding="utf-8",
    )
    current_path.write_text(
        json.dumps(_run(_row("fermat", "balanced", 32, "ok", 5.0), _row("pollard_rho", "balanced", 32, "ok", 2.0))),
        encoding="utf-8",
    )
    report = build_report(previous_path, current_path)
    assert report["summary"]["faster"] == 1
    assert report["summary"]["status_changes"] == 1
    table = format_table(report)
    assert "2.00×" in table and "timeout×1 -> ok×1 *" in table

    assert main([str(previous_path), str(current_path)]) == 0
    out = capsys.readouterr().out
    assert "Vergleich:" in out and "2.00×" in out

    assert main([str(previous_path), str(current_path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"] == report["summary"]
    assert payload["rows"] == report["rows"]

    with pytest.raises(SystemExit) as excinfo:
        main([str(previous_path), str(tmp_path / "missing.json")])
    assert excinfo.value.code == 2
    assert "could not read run JSON" in capsys.readouterr().err
