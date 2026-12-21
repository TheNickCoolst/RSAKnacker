from __future__ import annotations

import os
import platform
import subprocess
from unittest.mock import patch

from benchmarks.reporting import build_markdown_report
from benchmarks.worker import _cpu_info


def test_cpu_info_falls_back_when_processor_missing() -> None:
    with (
        patch.object(platform, "processor", return_value=""),
        patch.object(platform, "machine", return_value=""),
        patch.object(os, "cpu_count", return_value=None),
        patch.object(subprocess, "run", side_effect=OSError),
    ):
        info = _cpu_info()
    assert info["cpu_model"] == "unknown"
    assert info["cpu_count_logical"] == 1


def test_report_hardware_line_falls_back_when_processor_missing() -> None:
    with (
        patch.object(platform, "processor", return_value=""),
        patch.object(platform, "machine", return_value="fallback-machine"),
        patch.object(os, "cpu_count", return_value=None),
    ):
        report = build_markdown_report([], [32], ["pollard_rho"], ["balanced"], 1.0, 1)
    assert "fallback-machine" in report
    assert "1 CPU Cores" in report
