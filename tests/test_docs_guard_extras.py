from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".github" / "scripts" / "slop_guard.py"
NEW_FLAGS = (
    "--list-profiles",
    "--list-presets",
    "--fail-fast",
    "--json-only",
    "--max-failed-rows",
    "--leaderboard-top",
)
ENV_VARS = ("NO_COLOR", "RSAKNACKER_LANG", "GITHUB_STEP_SUMMARY")


def _load_guard() -> ModuleType:
    spec = importlib.util.spec_from_file_location("slop_guard_docs", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


slop_guard = _load_guard()


def test_repo_scan_skips_venv_and_other_ignored_dirs() -> None:
    assert slop_guard.should_skip(".venv/lib/python3.13/site-packages/packaging/metadata.py") is True
    assert slop_guard.should_skip("benchmarks/runner.py") is False


def test_all_workflow_actions_use_valid_refs() -> None:
    safe_ref = re.compile(r"^(?:[0-9a-f]{40}|v?\d+(?:\.\d+)*)$")
    workflow_dir = ROOT / ".github" / "workflows"
    checked = 0
    for path in sorted(workflow_dir.glob("*.yml")):
        for line in path.read_text(encoding="utf-8").splitlines():
            match = re.search(r"\buses:\s*([^\s#]+)", line)
            if match is None or match.group(1).startswith("./"):
                continue
            ref = match.group(1)
            assert "@" in ref, f"{path.name}: {ref}"
            assert safe_ref.match(ref.rsplit("@", 1)[1]), f"{path.name}: {ref}"
            checked += 1
    assert checked >= 8


def test_makefile_contains_expected_targets() -> None:
    text = (ROOT / "Makefile").read_text(encoding="utf-8")
    for target in ("install", "install-dev", "test", "format", "lint", "typecheck", "bench", "guard", "hooks", "list"):
        assert re.search(rf"^{re.escape(target)}:", text, re.MULTILINE), target


def test_gitignore_ignores_results_dir() -> None:
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "/results/" in lines
    assert "__pycache__/" in lines


def test_changelog_mentions_round_two() -> None:
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "Runde 2" in text and "201–300" in text


def test_dockerfile_uses_python_312_and_gpp() -> None:
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM python:3.12" in text
    assert "g++" in text


def test_requirements_are_exactly_pinned() -> None:
    runtime = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert re.search(r"^orjson==\d+\.\d+\.\d+", runtime, re.MULTILINE)
    dev = (ROOT / "requirements-dev.txt").read_text(encoding="utf-8")
    assert "-r requirements.txt" in dev
    for line in dev.splitlines():
        if line.startswith("-r ") or not line.strip():
            continue
        assert "==" in line, line


def test_pyproject_ruff_line_length() -> None:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "line-length = 120" in text
    assert 'target-version = "py312"' in text


def test_slop_guard_detects_silent_except() -> None:
    findings = slop_guard.check_line("demo.py", "    except ValueError: pass")
    assert [item[1] for item in findings] == ["silent-except"]


def test_slop_guard_detects_bare_except() -> None:
    findings = slop_guard.check_line("demo.py", "    except:")
    assert [item[1] for item in findings] == ["bare-except"]


def test_slop_guard_detects_debug_leftovers() -> None:
    breakpoint_findings = slop_guard.check_line("demo.py", "    breakpoint()")  # slop-ignore: fixture
    print_findings = slop_guard.check_line("demo.py", "    print('DEBUG value')")  # slop-ignore: fixture
    assert [item[1] for item in breakpoint_findings] == ["debug-leftover"]
    assert [item[1] for item in print_findings] == ["debug-leftover"]


def test_slop_guard_detects_hardcoded_github_token() -> None:
    token = "ghp_" + "A" * 30
    findings = slop_guard.check_line("demo.py", f'token = "{token}"')
    assert [item[1] for item in findings] == ["hardcoded-secret"]


def test_slop_guard_flags_unsafe_workflow_settings() -> None:
    workflow = "\n".join(
        [
            "on:",
            "  pull_request_target:",
            "permissions: write-all",
            "jobs:",
            "  demo:",
            "    steps:",
            "      - uses: actions/checkout@main",
        ]
    )
    findings = slop_guard.check_workflow_text("demo.yml", workflow)
    rules = {item[2] for item in findings}
    assert {"unsafe-trigger", "broad-permissions", "unpinned-action"} <= rules


def test_slop_guard_ignore_marker_suppresses_finding() -> None:
    assert slop_guard.check_line("demo.py", 'x = eval("1")  # slop-ignore') == []
    assert slop_guard.check_line("demo.py", "# TODO later  # slop-ignore") == []


def test_slop_guard_files_mode_reports_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    demo = tmp_path / "demo.py"
    demo.write_text('x = eval("1")\n', encoding="utf-8")  # slop-ignore: fixture
    code = slop_guard.main(["--root", str(tmp_path), "--files", "demo.py", "--json", "--no-workflows"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 1
    assert payload["errors"] == 1
    assert payload["findings"][0]["rule"] == "dynamic-exec"


@pytest.mark.parametrize("flag", NEW_FLAGS)
def test_readme_documents_new_flags(flag: str) -> None:
    assert flag in (ROOT / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("flag", NEW_FLAGS)
def test_readme_en_documents_new_flags(flag: str) -> None:
    assert flag in (ROOT / "README.en.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ENV_VARS)
def test_readme_documents_environment_variables(name: str) -> None:
    assert name in (ROOT / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ENV_VARS)
def test_readme_en_documents_environment_variables(name: str) -> None:
    assert name in (ROOT / "README.en.md").read_text(encoding="utf-8")


def test_readmes_document_profiles_and_link_ideas() -> None:
    german = (ROOT / "README.md").read_text(encoding="utf-8")
    english = (ROOT / "README.en.md").read_text(encoding="utf-8")
    for profile in ("balanced", "close_primes", "smooth", "unbalanced"):
        assert profile in german and profile in english
    assert "[IDEAS.md](IDEAS.md)" in german
    assert "[IDEAS.md](IDEAS.md)" in english


def test_readme_troubleshooting_mentions_output_dir_and_compare_dir() -> None:
    german = (ROOT / "README.md").read_text(encoding="utf-8")
    english = (ROOT / "README.en.md").read_text(encoding="utf-8")
    assert "not a file" in german or "keine Datei" in german
    assert "latest.json" in german and "latest.json" in english
    assert "Ordner" in german and "directory" in english


def test_changelog_mentions_new_flags() -> None:
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    for flag in NEW_FLAGS:
        assert flag in text
    assert "status_counts" in text and "generated_at" in text.upper().replace("GENERATED_AT", "generated_at")
