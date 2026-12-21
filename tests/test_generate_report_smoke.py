from __future__ import annotations

import scripts.generate_report as generate_report


def test_generate_report_smoke(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(generate_report, "OUTPUT_DIR", tmp_path / "results")
    monkeypatch.setattr(generate_report, "REPORT_PATH", tmp_path / "REPORT.md")
    monkeypatch.setattr(generate_report, "REPORT_SEEDS", (42,))

    assert generate_report.main() == 0

    report = (tmp_path / "REPORT.md").read_text(encoding="utf-8")
    for section in (
        "# 🔐 RSAKnacker — Benchmark & Research Report",
        "## 🏆 Algorithm Leaderboard",
        "## ⏱️ Runtime Percentiles (median / p50 / p95)",
        "## 📊 Profil: `balanced`",
        "## 🎲 Seed-Variation (quick, 5 Samples/Bit, 30 s Timeout)",
        "## Wiederkehrende Fehlschläge",
    ):
        assert section in report
