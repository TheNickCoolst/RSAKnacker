from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".github" / "scripts" / "slop_guard.py"


def _load_guard() -> ModuleType:
    spec = importlib.util.spec_from_file_location("slop_guard", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


slop_guard = _load_guard()


def _long_function_text(lines: int = slop_guard.FUNCTION_LENGTH_LIMIT + 5) -> str:
    body = "\n".join("    x = 1" for _ in range(lines - 1))
    return f"def too_long():\n{body}\n"


def test_long_function_warning() -> None:
    findings = slop_guard.check_long_functions("demo.py", _long_function_text())
    assert len(findings) == 1
    assert findings[0]["rule"] == "long-function"
    assert findings[0]["severity"] == "warning"
    assert "too_long" in findings[0]["message"]


def test_short_function_and_non_python_are_ignored() -> None:
    assert slop_guard.check_long_functions("demo.py", "def ok():\n    return 1\n") == []
    assert slop_guard.check_long_functions("demo.txt", _long_function_text()) == []


def test_long_function_ignore_marker_and_added_line_scope() -> None:
    marked = _long_function_text().replace("def too_long():", "def too_long():  # slop-ignore")
    assert slop_guard.check_long_functions("demo.py", marked) == []
    assert slop_guard.check_long_functions("demo.py", _long_function_text(), {1}) != []
    assert slop_guard.check_long_functions("demo.py", _long_function_text(), {2}) == []


def test_syntax_error_does_not_crash_guard() -> None:
    assert slop_guard.check_long_functions("broken.py", "def broken(:\n") == []


def test_existing_repo_has_no_long_function_findings() -> None:
    for path in ROOT.rglob("*.py"):
        if any(part in {".git", "__pycache__", ".pytest_cache", ".venv"} for part in path.parts):
            continue
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        assert slop_guard.check_long_functions(rel, text) == [], rel


@pytest.mark.parametrize(
    "path,name",
    [
        ("benchmarks/reporting.py", "build_markdown_report"),
        ("benchmarks/runner.py", "main"),
    ],
)
def test_known_runner_exceptions_are_documented(path: str, name: str) -> None:
    assert (path, name) in slop_guard.LONG_FUNCTION_EXCEPTIONS


def test_json_output_reports_errors_warnings_and_findings(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    demo = tmp_path / "demo.py"
    demo.write_text(
        "# TODO later\ntry:\n    pass\nexcept:\n    pass\n",  # slop-ignore: test fixture marker
        encoding="utf-8",
    )
    code = slop_guard.main(
        [
            "--root",
            str(tmp_path),
            "--files",
            "demo.py",
            "--json",
            "--no-workflows",
        ]
    )
    payload = json.loads(capsys.readouterr().out)
    assert code == 1
    assert payload["schema_version"] == 1
    assert payload["ok"] is False
    assert payload["errors"] == 1 and payload["warnings"] == 1
    rules = {item["rule"] for item in payload["findings"]}
    assert rules == {"bare-except", "cleanup"}
    assert all(item["file"] == "demo.py" for item in payload["findings"])


def test_json_output_ok_when_clean(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    clean = tmp_path / "clean.py"
    clean.write_text("x = 1\n", encoding="utf-8")
    code = slop_guard.main(
        [
            "--root",
            str(tmp_path),
            "--files",
            "clean.py",
            "--json",
            "--no-workflows",
        ]
    )
    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    assert payload == {
        "schema_version": 1,
        "ok": True,
        "errors": 0,
        "warnings": 0,
        "findings": [],
    }
