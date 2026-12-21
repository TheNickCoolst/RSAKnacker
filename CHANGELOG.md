# Changelog

Knappe Übersicht der gemergten Änderungen. Die Einträge folgen `git log` und den PR-Titeln.

## Unreleased

- Runde 2 (Ideen 201–300): neue CLI-Optionen `--list-profiles`, `--list-presets`, `--fail-fast`, `--json-only`, `--max-failed-rows`, `--leaderboard-top`; `--output-dir` expandiert `~` und lehnt Dateien ab; `--compare` liest Ordner; `RSAKNACKER_LANG` setzt die Standardsprache; Warnung bei `--jobs` mit `--no-isolation`; `--worker` lehnt `--dry-run` ab; `--max-failed-rows` und `--leaderboard-top` validieren gegen 0.
- `latest.json` enthält `status_counts`; Report-Fußzeile mit `Erzeugt:`/`Generated:`; `build_markdown_report` akzeptiert `generated_at`, `max_failed_rows` und `leaderboard_limit`; Fehler-Tabelle wird mit Hinweiszeile gekürzt.
- `benchmarks/dataset.py`: `PROFILES`-Dict mit Beschreibungen; `algorithms/ecm.py`: `STAGE2_FACTOR`; `pollard_p1`/`williams_p_plus_1`: öffentliche Konstanten `BASES`/`BOUNDS` und `SEED_VALUES`/`BOUNDS`.
- Tests für neue Flags, Report-Optionen, Statistik, Worker-Validierung, Slop-Guard-Regeln und Doku; bestehende Repo-Prüfung überspringt jetzt `.venv`.
- README und README.en um neue CLI-Optionen, Profilliste, Umgebungsvariablen (`NO_COLOR`, `RSAKNACKER_LANG`, `GITHUB_STEP_SUMMARY`) und Fehlerbehebung erweitert; Makefile-Ziel `list`.

- `tests/test_generate_report_smoke.py` ergänzt: Smoke-Test für den REPORT-Generator (fester Seed, erwartete Abschnitte); quick-Preset läuft in ~7 s (< 60 s).

- `benchmarks/reporting.py`: Hardware-Zeile fällt bei fehlender CPU-Info auf `unknown`/`platform.machine()` zurück; `tests/test_cpu_info.py` prüft den Fallback.

- `tests/test_report.py` ergänzt: prüft `REPORT.md` auf konsistente Status-Zahlen, geordnete Perzentile, plausible Leaderboard-Werte und nicht-negative Kurvenwerte.

- `scripts/generate_report.py` ergänzt: reproduzierbarer Benchmark-Lauf (fester Seed 42, 5 Samples/Bit, quick-Preset) erzeugt `REPORT.md` mit echten Messwerten und Umgebung; IDEAS #200 abgehakt.

- `.github/dependabot.yml` geprüft und abgerundet: monatliche Updates für GitHub Actions und pip, begrenzte offene PRs, Labels und Commit-Prefix; README-Dateiliste ergänzt (#199).

- Reproduzierbares `Dockerfile` (Python 3.12 + g++ + native Build) und `.devcontainer/devcontainer.json` für Codespaces/VS Code ergänzt; Validierungstest in `tests/test_docker.py` (#179, #180).

- Vollständige englische README (`README.en.md`) mit wechselseitigem Link in `README.md` angelegt; Dateiliste ergänzt (#160, #196).

- CI-Matrix mit Python `3.12` und `3.13` nachweislich grün in PR #36; IDEAS #137 abgehakt.

- README: echtes Beispiel der `benchmark diff`-Job-Summary mit stabilem Marker, Regressionstabelle und `::warning::`-Hinweisen dokumentiert (#169).

- Langlebiger Worker-Server-Modus `--worker` (JSON-Zeilen auf `stdin`/`stdout`, ein persistenter Arbeitsprozess, Timeout-Neustart, Fehler pro Anfrage) mit Tests (#035).
- Fehlermeldungen und Abbruchmeldung (`Aborted.`) einheitlich auf Englisch; neues Logging-Modul `benchmarks/log.py` mit `--quiet` und `--verbose` statt `print` im Runner (#191, #192).
- Workflow `RSA Factorization Benchmark`: Native-Bibliothek als Artefakt, PR-Benchmark-Diff gegen `main` mit Kommentar, Regressionswarnung und Job-Summary; Kommentar wird auf fremden Forks übersprungen (#164–#167).
- Workflow `RSA Factorization Benchmark` erweitert: Test-Matrix mit Python `3.12`/`3.13` auch bei Push auf `main`, pip-Cache, manueller Preset-Input inklusive `demo-2048` sowie zusammengeführter Status-Check `tests` für den Auto-Merge.
- Praxis-Beispiele im Ideen-Template (`algorithms/custom_idea_template.py`) und kompaktes Mermaid-Architekturdiagramm in der README ergänzt; Vorlagen `.github/ISSUE_TEMPLATE/new-idea.md` und `.github/pull_request_template.md` angelegt.
- Formatierung mit `ruff format` vereinheitlicht; Makefile-Ziel `format`, Formatprüfung in `lint` und CI sowie README ergänzt. Tote Konstante `WHEEL_MODULUS` entfernt; alle Hilfsfunktionen geprüft (Re-Exports und Test-Imports bleiben erhalten).
- Statuswerte in `benchmarks/status.py` zentralisiert und doppelte Report-/Vergleichslogik in `benchmarks/reporting.py` und `benchmarks/compare_runs.py` reduziert; JSON- und CLI-Ausgaben bleiben unverändert.
- Fehlende API-Docstrings für öffentliche Funktionen, Klassen und Methoden ergänzt.
- `pyproject.toml` mit Regeln für `ruff` und `mypy` ergänzt; Lint- und Typ-Hinweise ohne Verhaltensänderung bereinigt; Makefile um `lint` und `typecheck` erweitert und README aktualisiert.
- Lokaler Slop-Guard-Pre-Commit-Hook über `scripts/install_hooks.sh` und Makefile-Ziel `hooks` ergänzt.
- Workflow-Rechte geprüft: `contents: read` als Standard, Schreibrechte nur gezielt für Auto-Merge und CodeQL.
- `benchmarks/runner.py` in `benchmarks/worker.py` und `benchmarks/reporting.py` aufgeteilt; alte Symbole bleiben über `benchmarks.runner` importierbar.
- Abhängigkeiten getrennt: `requirements.txt` (Laufzeit, exakt gepinnt) und `requirements-dev.txt` (Entwicklung, exakt gepinnt); Makefile um `install` und `install-dev` ergänzt.
- `CHANGELOG.md` angelegt.

## 2026-12-21

- **#31**: `slop_guard.py --json` mit `schema_version`/`ok`, Makefile mit `test`/`bench`/`guard`, `benchmarks/compare_runs.py` für Speedup- und Status-Diff, README-Fehlerbehebung und Lizenz-/Ressourcenhinweise.
- **#30**: Laufzeit- und Coverage-Messung, Slop-Guard-Regel `long-function`, README-Architektur und Beispielausgabe eines `--preset quick`-Laufs.
- **#29**: Queue-vs-SimpleQueue-Messung dokumentiert, Spawn-Wächter mit Test geprüft, Ideen-Template aktualisiert.
- **#28**: C++-Probedivision als Idee `idea_cpp_trial_division`, Fortschritt beim Erzeugen von Testserien, `tests/conftest.py`, Typhinweise und JSON-Schema-Kommentare.
- **#27**: Wheel-Vergleich 2310/510510/9699690, `--lang`, `--color` und Mutationstest für `verify_factors`.
- **#26**: Konfigurierbare Rho-Batchgröße, Fehlschlag-Ursachen für p-1/p+1 dokumentiert, JSON-Cache für Testserien.
- **#25**: QS-Siebintervall und GF(2)-Statistik verbessert, Speichergrenzen dokumentiert.
- **#24**: Strg+C sauber behandelt, Miller-Rabin-Sieb vorgeschaltet, Basen dokumentiert, Orphan-Test ergänzt.
- **#23**: Lehman-Fermat-Idee, optionaler Worker-Traceback, klare Profil-Spalte, Registry-Test.
- **#22**: ECM-Stufe 2, dokumentierte Grenzen, CSV-Import eigener Testzahlen.
- **#21**: Pollard p-1 mit mehreren Basen, Williams p+1 mit mehreren Startwerten, Profil `unbalanced`.
- **#20**: Native-Bibliothek mit Ladezeit, Importzeit, Fingerprint und klarer Compiler-Fehlermeldung; CLI-Beispiele.
- **#19**: Worker-Aufwärmlauf, SIGTERM-Handling, Ressourcenlimits, Kontexttest und `--no-isolation`.
- **#18**: CPU-Details, Peak-RSS, mehrere Profil-Charts, Timeout-Chart und Laufvergleich.
- **#17**: `--warmup`, `--leaderboard-sort`, Worker-Startzeit, `--bits-file` und Fortschrittszeile.
- **#16**: Schneller Stopp toter Worker, Orphan-Test, CSV-Export, kompaktes JSON und einmalige Step-Summary.
- **#15**: Median, p50/p95-Perzentile, Timeout-Zählung und gekürzte n-Werte im Report.
- **#14**: Worker-Neustartgründe, Task-IDs und einheitliche Dezimalstellen.
- **#13**: Parallele Ausführung mit `--jobs` und Kennzeichnung im Report.
- **#10**: Bitgrößen-Presets `quick`, `standard` und `extreme`.
- **#6**: Schnellere Wheel-Trial-Division und erweiterte CLI.
- **#1–#5, #7–#9, #11–#12**: GitHub-Actions-Prüfungen, Auto-Merge, Slop-Guard, Dependabot, Property-Tests und Dokumentation.
- Frühere Commits: Python- und C++20-Baselines, native Montgomery/SQUFOF/QS/MPQS/SIQS/ECM/p-1/ILP-Rho-Ideen, interaktiver 2048-Bit-Labortest.
