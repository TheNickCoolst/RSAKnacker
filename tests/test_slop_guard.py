from __future__ import annotations

import importlib.util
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
        if any(part in {".git", "__pycache__", ".pytest_cache"} for part in path.parts):
            continue
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        assert slop_guard.check_long_functions(rel, text) == [], rel


@pytest.mark.parametrize("name", ["build_markdown_report", "main"])
def test_known_runner_exceptions_are_documented(name: str) -> None:
    assert ("benchmarks/runner.py", name) in slop_guard.LONG_FUNCTION_EXCEPTIONS
