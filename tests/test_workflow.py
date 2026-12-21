from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_workflow_publishes_native_artifact_and_pr_diff() -> None:
    text = (ROOT / ".github" / "workflows" / "rsa-benchmark.yml").read_text(encoding="utf-8")
    assert "Upload native library artifact" in text
    assert "native-library-py${{ matrix.python-version }}" in text
    assert "name: native-library" in text
    assert "pr-benchmark:" in text
    assert "benchmark_diff" in text
    assert "baseline-results/latest.json" in text
    assert "GITHUB_STEP_SUMMARY" in text
    assert "gh pr comment" in text
    assert "github.event.pull_request.head.repo.full_name == github.repository" in text
    assert "pull_request_target" not in text
