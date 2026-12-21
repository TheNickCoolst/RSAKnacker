# 🔐 RSAKnacker — High-Performance RSA Factorization & Research Lab

English version: [README.en.md](README.en.md)

Ein modulares **Python + C++20 (64/128/256-Bit CIOS Montgomery)** Benchmark- und Experimentier-Labor, um mit **GitHub Actions** reproduzierbar zu messen, wie lange aktuelle RSA-Faktorisierungsalgorithmen brauchen — und um **eigene neue Ideen** direkt im Leaderboard dagegen antreten zu lassen.

## ⚡ 21 Algorithmen (Baselines + Native C++20 Ideen bis 250 Bit)

| Algorithmus | Typ | Sprache | Highlight |
|---|---|---|---|
| `trial_division` | 📏 Baseline | Python | Wheel-510510-Trial-Division bis √n |
| `fermat` | 📏 Baseline | Python | Nahe Primzahlen (`close_primes`) |
| `pollard_rho` | 📏 Baseline | Python | Brent-Rho + Batch-GCD |
| `pollard_p1` | 📏 Baseline | Python | Glattes `p - 1` |
| `williams_p1` | 📏 Baseline | Python | Lucas-Folgen für glattes `p + 1` |
| `ecm` | 📏 Baseline | Python | Lenstra Elliptic Curve Method (Stages 1+2) |
| `quadratic_sieve` | 📏 Baseline | Python | Subexponentielles Sieb (GF(2) Bitmasks) |
| `cpp_pollard_rho` | 📏 Baseline | **C++20** | 64/128/256-Bit CIOS Montgomery Brent-Rho (`ctypes`) |
| `idea_hybrid_v1` | 🧪 Idea | Python | Adaptives Portfolio (Wheel → Fermat → p-1 → 256-Batch Rho) |
| `idea_fermat_lehman` | 🧪 Idea | Python | Lehman-Faktorisierung: Fermat-Suche mit Multiplikatoren k bis ∛n |
| `idea_cpp_trial_division` | 🧪 Idea | **C++20** | Einfache Probedivision bis √n (Idea, ausdrücklich keine Baseline) |
| `idea_cpp_parallel_rho` | 🧪 Idea | **C++20** | Multi-Core Montgomery Rho + 99,2%-Bitmask-Fermat |
| `idea_cpp_ilp_rho` | 🧪 Idea | **C++20** | **4-Way Superscalar ILP** (16 parallele Streams über alle Kerne) |
| `idea_cpp_squfof` | 🧪 Idea | **C++20** | Shanks SQUFOF (32-Bit L1-Cache + QR-Bitmask-Filter) |
| `idea_cpp_hart` | 🧪 Idea | **C++20** | William Hart's One-Line Factorizer (99,2%-QR-Filter) |
| `idea_cpp_pm1` | 🧪 Idea | **C++20** | 64/128/256-Bit CIOS Montgomery `p - 1` (bis 250 Bit!) |
| `idea_cpp_ecm` | 🧪 Idea | **C++20** | Multi-Core 64/128/256-Bit CIOS Montgomery ECM |
| `idea_cpp_qs` | 🧪 Idea | **C++20** | Multi-Core 1-LP Single-Poly QS + SWAR `0x80` Scanner |
| `idea_cpp_mpqs` | 🧪 Idea | **C++20** | Multi-Core 1-LP MPQS + Knuth-Schroeppel + SWAR `0x80` |
| `idea_cpp_siqs` | 🧪 Idea | **C++20** | **True SIQS** (Gray-Code `O(1)`-Switch + Barrett-Trial-Div + Batching) |
| `idea_cpp_uber_hybrid` | 🧪 Idea | **C++20** | **Multi-Core Race** (Fermat + SQUFOF + SIQS + 4-Way ILP Rho + Mont256 ECM) |

## 🚀 Benchmark auf GitHub Actions starten

1. Öffne **Actions** → **RSA Factorization Benchmark** → **Run workflow**.
2. Wähle ein Preset (`quick`, `standard`, `extreme`, `demo-2048`) oder eigene `bits` (z. B. `48,64,72,80,88,96,128,144`), Profil (`balanced`, `close_primes`, `smooth`, `unbalanced`, `all`) und Timeout.
3. Auswertung (🏆 Leaderboard, 📊 Tabellen, 📈 Mermaid-Chart & 🔮 RSA-2048-Extrapolation) erscheint direkt in der **GitHub Actions Job Summary**.

Der Test-Job läuft bei Pull Requests und bei Push auf `main` mit Python `3.12` und `3.13`. Beide Jobs nutzen den pip-Cache (`cache: "pip"`) und minimale Rechte (`contents: read`). Der manuell wählbare Input `preset` unterstützt `quick`, `standard`, `extreme` und `demo-2048`; eigene `bits` haben Vorrang.

Der Workflow speichert die gebaute Native-Bibliothek (`native/libfast_factor.so` und `native/fast_factor`) als Artefakt (`native-library-py3.12`/`py3.13` in der Test-Matrix, `native-library` im Benchmark-Job).

Bei Pull Requests läuft zusätzlich der Job `benchmark diff`. Er misst das schnelle Preset auf `main` (Baseline) und auf dem PR, vergleicht beide Läufe mit `benchmarks.benchmark_diff` und veröffentlicht die Diff-Tabelle in der Job-Summary. Auf PRs aus demselben Repository schreibt er das Ergebnis als Kommentar in den PR; auf fremden Forks überspringt er den Kommentar, weil der Tokens dort keine Schreibrechte hat. Eine Warnung (`::warning::`) erscheint, wenn ein Fall mindestens 2× langsamer ist als die Baseline (ab 0,005 s Baseline-Median) oder sich sein Status verschlechtert. Die Warnung blockiert den Merge nicht; die PR-Rechte bleiben auf `contents: read` plus `pull-requests: write` im Diff-Job begrenzt.

### Beispiel der Job-Summary (`benchmark diff`)

Der Job hängt den von `benchmarks.benchmark_diff` erzeugten Markdown-Block an `GITHUB_STEP_SUMMARY` an und nutzt ihn als PR-Kommentar. Der stabile Marker ist `<!-- rsa-benchmark-diff -->`. Echtes Beispiel (synthetische Läufe, 32-Bit-Fälle):

```markdown
<!-- rsa-benchmark-diff -->
## Benchmark diff: `main` -> `PR`

- Rows: 3 | comparable: 2 | faster: 0 | slower: 2 | equal: 0 | status changes: 1
- Regression rule: warning when a case is at least 2x slower than the baseline (baseline median >= 0.005s) or its status gets worse

### ⚠️ Regression warnings (2)

- `fermat` (balanced, 32-bit): 0.0200s -> 0.0600s (3.00x slower)
- `pollard_rho` (balanced, 32-bit): status became worse

| Algorithm | Profile | Bits | Baseline (s) | Current (s) | Speedup | Delta (s) | Status baseline -> current |
|---|---|---|---|---|---|---|---|
| `fermat` | `balanced` | 32 | 0.0200 | 0.0600 | 0.33× | +0.0400 | ok×1 -> ok×1 |
| `pollard_rho` | `balanced` | 32 | 0.0100 | — | — | — | ok×1 -> timeout×1 * |
| `trial_division` | `balanced` | 32 | 0.0010 | 2.0000 | 0.00× | +1.9990 | ok×1 -> ok×1 |
```

Zusätzlich schreibt der Job `::warning::`-Zeilen für jede Regression und setzt im GitHub-Environment `regressions` und `regression_warning`. Die Warnungen blockieren den Merge nicht.

### 2048-Bit-Labortest lokal ausführen

```bash
python3 -m benchmarks.runner --demo-2048 --samples 3 --repeat 10
```

Mit `--repeat 10` startet Python einmal und prüft dieselben drei Testzahlen
zehnmal. Jede der 30 Messungen steht mit `run_index` und `sample_index` in
`results/latest.json`. Ohne `--repeat` läuft die Demo lokal einmal. In GitHub
Actions sind für `demo-2048` zehn Durchläufe voreingestellt.

Für mehrere Testserien hintereinander bleibt Python mit dieser Option geöffnet.
Mit `python3 -m pip install -r requirements.txt` erhältst du unter CPython
den schnelleren JSON-Encoder `orjson` in der gepinnten Version. Ohne ihn nutzt die Demo die Standardbibliothek.

```bash
python3 -m benchmarks.runner --demo-2048 --repeat 10 --interactive
```

Die erste Serie startet sofort. Mit **Enter** berechnest und prüfst du alle
30 Ergebnisse erneut. Mit **q** und **Enter** beendest du die Sitzung.
**Strg+C** beendet die Warteschleife sauber und stoppt den Arbeitsprozess.
Die Sitzung bereitet die Testzahlen einmal vor. Jede Serie ersetzt beide
Berichte und zeigt die Zusammenfassung sowie mögliche Fehler im Terminal.
Die Serienzeit umfasst Berechnung, Prüfung und Berichte. Die einmalige
Vorbereitung wird separat ausgewiesen. Die Wartezeit auf die Eingabe zählt
nicht mit.

Jede Testzahl ist das Produkt zweier absichtlich naher 1024-Bit-Primzahlen.
Für den Standard-Seed 42 und bis zu drei Beispiele lädt der Runner die Produkte
aus `benchmarks/demo_2048.txt`. Bei einem anderen Seed oder mehr Beispielen
erzeugt er die komplette Serie neu. Fermat berechnet die Faktoren bei jedem Lauf.
Auf macOS und Linux laufen die gespeicherten Beispiele bei freiem `SIGALRM`
direkt im Hauptprozess. Sonst nutzt der Runner einen eigenen Arbeitsprozess.
Der Runner startet diesen Prozess einmal und verwendet ihn für alle Beispiele
weiter. Nach einem Timeout oder Absturz startet er einen neuen Prozess.
Das Zeitlimit gilt in beiden Fällen pro Beispiel.
Der Runner prüft das Ergebnis und protokolliert Vorbereitung und Faktorisierung
getrennt in `results/latest.json` und `results/summary.md`. Die Messwerte gelten
nur für diese künstlichen Beispiele und lassen sich nicht auf reguläre
RSA-2048-Schlüssel übertragen.

## 🛠️ Lokal ausführen

Kurzer Benchmark-Lauf mit Preset:

```bash
python3 -m benchmarks.runner --preset quick --algorithms all --profile balanced --timeout 12 --samples 3 --output-dir results
```

Oder mit eigenen Bitgrößen:

```bash
python3 -m benchmarks.runner --bits "32,40,48,56" --algorithms all --profile balanced --timeout 12 --samples 3 --output-dir results
```

Abhängigkeiten und Tests:

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
```

`requirements.txt` enthält nur die Laufzeitabhängigkeit `orjson` (exakt gepinnt). `requirements-dev.txt` ergänzt `pytest`, `ruff` und `mypy` in gepinnter Version.

Tests, Lint, Typprüfung, Benchmark und Slop-Guard über das Makefile:

```bash
make install-dev
make test
make format
make lint
make typecheck
make bench
make guard
make hooks
```

### Lint, Typprüfung und lokaler Pre-Commit-Hook

Die Regeln stehen in `pyproject.toml`:

```bash
python3 -m ruff format .
python3 -m ruff check .
python3 -m ruff format --check .
python3 -m mypy
```

- `make format` formatiert alle Python-Dateien mit `ruff format`. `make lint` prüft zusätzlich mit `ruff format --check .`, ob die Formatierung eingehalten ist; die CI macht dieselbe Prüfung.
- `ruff` prüft `E`, `F`, `I`, `UP`, `B`, `SIM`, `C4` und `RUF`. Zeilenlänge (`E501`) und deutsche Typografie (`RUF001`–`RUF003`) sind bewusst ausgeklammert; `algorithms/__init__.py` darf wegen der Importzeitmessung `E402` auslösen.
- `mypy` prüft `algorithms/`, `benchmarks/`, `tests/` und `.github/scripts/slop_guard.py` mit `check_untyped_defs`, `warn_unused_ignores` und `no_implicit_optional`. Für die optionale Bibliothek `orjson` fehlt eine Stub-Datei; sie ist in `pyproject.toml` als optionales Modul eingetragen.

Der lokale Pre-Commit-Hook installiert und startet den Slop-Guard vor jedem Commit:

```bash
make hooks
```

Das Skript `scripts/install_hooks.sh` legt `.git/hooks/pre-commit` an. Der Hook prüft alle Änderungen gegen `HEAD` mit `.github/scripts/slop_guard.py --base HEAD` und blockiert Commits bei Slop-Guard-Fehlern. Zum Entfernen löschst du `.git/hooks/pre-commit`.

Zwei Benchmark-JSON-Läufe lokal vergleichen (Speedup, Delta und Status-Änderungen):

```bash
python3 -m benchmarks.compare_runs results/old/latest.json results/latest.json
python3 -m benchmarks.compare_runs results/old/latest.json results/latest.json --json
```

Native-Bibliothek neu bauen (macOS/Linux, g++):

```bash
g++ -O3 -march=native -flto -funroll-loops -pthread -std=c++20 -shared -fPIC -DBUILD_SHARED_LIB native/fast_factor.cpp -o native/libfast_factor.so
```

Slop-Guard für den Diff gegen HEAD:

```bash
python3 .github/scripts/slop_guard.py --base HEAD
```

### Slop-Guard-Regeln

Der Guard prüft geänderte Zeilen, explizite Dateien oder alle Dateien. Fehler brechen mit Exit-Code 1 ab, Warnungen nicht.

- Fehler: Merge-Konfliktmarker, mögliche Secrets, Debug-Code, nacktes `except:`, verschlucktes `except ...: pass`, `eval`/`exec`/`__import__` und unsichere Workflow-Angaben.
- Warnungen: `console.log`/`console.debug`, `TODO`/`FIXME`/`XXX` und Python-Funktionen über 150 Zeilen (`long-function`).
- Bestehende Ausnahmen für lange Funktionen: `build_markdown_report` in `benchmarks/reporting.py` und `main` in `benchmarks/runner.py`.
- `# slop-ignore` unterdrückt einen Befund in dieser Zeile; bei Funktionen steht `# slop-ignore` in der `def`-Zeile.
- `--json` gibt strukturiertes JSON mit `schema_version`, `ok`, `errors`, `warnings` und `findings` aus. Bei Fehlern bleibt der Exit-Code 1.

### Architekturüberblick

```mermaid
flowchart LR
    CLI["benchmarks/runner.py<br/>CLI + Ablauf"] --> Dataset["benchmarks/dataset.py<br/>Testfälle + Cache"]
    CLI --> Worker["benchmarks/worker.py<br/>isolierter Worker"]
    Worker --> Algos["algorithms/<br/>Python + C++20"]
    Algos --> Native["native/fast_factor.cpp<br/>via ctypes"]
    CLI --> Reporting["benchmarks/reporting.py<br/>Report + CSV"]
    Reporting --> Status["benchmarks/status.py"]
    CLI --> Results["results/<br/>latest.json + summary.md"]
    Compare["benchmarks/compare_runs.py"] --> Results
    Guard[".github/scripts/slop_guard.py"] --> CI[".github/workflows/"]
```

- `algorithms/base.py`: Schnittstelle `Factorizer`, `verify_factors` und Kategorie `baseline`/`idea`.
- `algorithms/__init__.py`: Registry `ALGORITHMS` und Auswahl über `get_algorithms`.
- `algorithms/*.py`: Python-Baselines und Ideen; `cpp_factorizers.py` bindet die C++20-Modi aus `native/fast_factor.cpp` per `ctypes` an.
- `benchmarks/dataset.py`: deterministische Testfall-Erzeugung, Miller-Rabin-Test und JSON-Cache.
- `benchmarks/runner.py`: CLI, Ablaufsteuerung, isolierter Arbeitsprozess mit Queue und Neustart; re-exportiert die alten Symbole für Tests.
- `benchmarks/worker.py`: Worker-Schleife, Zeitlimits, Demo-Timer, Messung und Fehlerformatierung.
- `benchmarks/log.py`: Logging-Setup (`--quiet`/`--verbose`), Info-Ausgabe auf `stdout`, Warnungen und Fehler auf `stderr`.
- `benchmarks/reporting.py`: Statistik, Formatierung, CSV/JSON-Hilfen, Farbausgabe und Markdown-Report.
- `benchmarks/benchmark_diff.py`: Markdown-Diff, Regressionswarnungen und GitHub-Ausgaben für den PR-Benchmark-Job.
- `benchmarks/status.py`: gemeinsame Status-Konstanten (`ok`, `timeout`, `failed`, `error`).
- `benchmarks/compare_runs.py`: lokaler Vergleich zweier `latest.json`-Läufe mit Speedup- und Status-Diff.
- `tests/`: Unit- und Eigenschaftstests; `tests/conftest.py` enthält gemeinsame Fixtures.
- `Makefile`: Ziele `install`, `install-dev`, `test`, `format`, `lint`, `typecheck`, `bench`, `guard` und `hooks` für lokale Abläufe.
- `pyproject.toml`: Regeln für `ruff` und `mypy`.
- `scripts/install_hooks.sh`: installiert den lokalen Slop-Guard-Pre-Commit-Hook.
- `.github/workflows/`: minimal berechtigte Workflows (`contents: read`, gezielte Schreibrechte nur für Auto-Merge und CodeQL).

### Beispielausgabe `--preset quick`

Befehl:

```bash
python3 -m benchmarks.runner --preset quick --algorithms trial_division,fermat,pollard_rho --samples 1 --timeout 5 --output-dir results
```

Gekürzte echte Ausgabe (Lauf vom 2026-12-21):

```text
Erzeuge Fall 1 von 4
Erzeuge Fall 2 von 4
Erzeuge Fall 3 von 4
Erzeuge Fall 4 von 4
Fall 1 von 12 | [balanced |  32-bit | #1] trial_division         -> ok      (249 µs)
Fall 2 von 12 | [balanced |  32-bit | #1] fermat                 -> ok      (81 µs)
Fall 3 von 12 | [balanced |  32-bit | #1] pollard_rho            -> ok      (83 µs)
Fall 4 von 12 | [balanced |  40-bit | #1] trial_division         -> ok      (4.72 ms)
Fall 5 von 12 | [balanced |  40-bit | #1] fermat                 -> ok      (11 µs)
Fall 6 von 12 | [balanced |  40-bit | #1] pollard_rho            -> ok      (101 µs)
Fall 7 von 12 | [balanced |  48-bit | #1] trial_division         -> ok      (60.76 ms)
Fall 8 von 12 | [balanced |  48-bit | #1] fermat                 -> ok      (9.67 ms)
Fall 9 von 12 | [balanced |  48-bit | #1] pollard_rho            -> ok      (1.45 ms)
Fall 10 von 12 | [balanced |  56-bit | #1] trial_division         -> ok      (1.084 s)
Fall 11 von 12 | [balanced |  56-bit | #1] fermat                 -> ok      (37.07 ms)
Fall 12 von 12 | [balanced |  56-bit | #1] pollard_rho            -> ok      (639 µs)

# 🔐 RSAKnacker — Benchmark & Research Report

- **Config:** Preset=`quick` | Bits=`32,40,48,56` | Samples/Bit=`1` | Timeout=`5.0s`
- **Runner:** 1.2.0 | **Status:** 12 ok, 0 timeout, 0 failed, 0 error

## 🏆 Algorithm Leaderboard

| Rank | Algorithm | Type | Max Bits Factored (test data) | Wins | Timeouts | Avg Speedup vs `pollard_rho` |
|---|---|---|---|---|---|---|
| #1 | `pollard_rho` | 📏 BASE | **56-bit** | 2 | 0 | **1.00×** |
| #2 | `fermat` | 📏 BASE | **56-bit** | 2 | 0 | **0.39×** |
| #3 | `trial_division` | 📏 BASE | **56-bit** | 0 | 0 | **0.02×** |

## 📊 Profil: `balanced`

| Bits | `trial_division` | `fermat` | `pollard_rho` | 🏆 Fastest |
|---|---|---|---|---|
| **32-bit** | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `fermat` (0.00 s) |
| **40-bit** | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `fermat` (0.00 s) |
| **48-bit** | ✅ 0.06 s | ✅ 0.01 s | ✅ 0.00 s | `pollard_rho` (0.00 s) |
| **56-bit** | ✅ 1.08 s | ✅ 0.04 s | ✅ 0.00 s | `pollard_rho` (0.00 s) |
```

Der Lauf schreibt zusätzlich `results/latest.json` und den vollständigen `results/summary.md` mit Perzentilen, Mermaid-Kurve und Extrapolation.

### CLI-Regeln

- `--bits` braucht ganze Zahlen ab 16. Doppelte Bitgrößen werden entfernt und aufsteigend sortiert.
- `--preset quick|standard|extreme` wählt die Bitgrößen. Ein gesetztes `--preset` überschreibt `--bits`.
- `--demo-2048` überschreibt `--preset`, `--bits`, Profil und Algorithmen.
- `--timeout` muss größer als 0 sein.
- `--samples` muss mindestens 1 sein.
- Eingabefehler beenden den Runner mit Exit-Code 2.
- `--list-algorithms` zeigt alle Algorithmen mit Kategorie und Beschreibung.
- `--version` zeigt die Runner-Version.
- `--algorithms` lehnt doppelte Namen ab.
- `--dry-run` erzeugt die Testserie und zeigt die Fälle, ohne zu messen.
- `--quiet` unterdrückt die Einzelzeilen und den Report auf dem Terminal. Fehler und Warnungen gehen weiter auf `stderr`.
- `--verbose` gibt zusätzliche Debug-Zeilen aus (`benchmarks/log.py`), etwa aufgelöste Algorithmen, Vorbereitungszeit, Worker-Start und Ausgabedateien. `--quiet` und `--verbose` schließen sich gegenseitig aus.
- `--worker` startet einen langlebigen Server-Modus: Der Runner liest JSON-Zeilen von `stdin` und antwortet je Zeile mit einer JSON-Zeile auf `stdout`. Ein isolierter Arbeitsprozess bleibt über mehrere Aufträge bestehen. Ein Timeout oder Absturz startet den nächsten Worker neu. Jede Anfrage hat die Form `{"id": 1, "n": 10403, "algorithms": ["fermat"], "timeout": 5}` (`id` und `timeout` sind optional; `algorithms` akzeptiert `all`, eine kommagetrennte Zeichenkette oder eine Liste). Die Antwort enthält `ok`, `results`, `worker_restarts`, `worker_pid` oder `error`.

```bash
printf '%s\n' '{"id": 1, "n": 10403, "algorithms": ["fermat"], "timeout": 5}' \
  | python3 -m benchmarks.runner --worker
```

- Fehlermeldungen und Abbruchmeldungen (`Aborted.`) sind einheitlich auf Englisch.
- `--jobs N` rechnet Fälle parallel mit N Arbeitsprozessen (Standard: 1). Werte über 1 markiert der Report als `parallel` und weist darauf hin, dass Einzelmessungen verfälscht werden. `--demo-2048` läuft weiter seriell.
- `--csv` schreibt zusätzlich `results.csv` mit einer Zeile pro Fall.
- `--compact-json` schreibt `latest.json` ohne Einrückung und spart dadurch Platz.
- `--bits-file PFAD` liest Bitgrößen aus einer Datei (Komma, Leerzeichen oder Zeilen; `#`-Kommentare werden ignoriert).
- `--warmup` führt vor der Messung je Algorithmus einen Aufwärmfall aus, der nicht in die Ergebnisse zählt.
- `--leaderboard-sort wins|max_bits` wählt die Leaderboard-Reihenfolge (Standard: `wins`).
- `--lang de|en` wählt die Sprache des Markdown-Reports (Standard: `de`).
- `--color auto|always|never` steuert die farbige Terminal-Ausgabe (Standard: `auto`, also nur im Terminal).
- `trial_division` nutzt standardmäßig das Rad 510510; der Docstring vergleicht die Räder 2310, 510510 und 9699690 inklusive Startkosten.
- Ohne `--quiet` zeigt der Runner beim Erzeugen vieler Fälle `Erzeuge Fall x von y` und je Fall eine kompakte Zeile mit `Fall x von y`.
- `--compare PFAD` vergleicht den Lauf mit einer früheren `latest.json` und ergänzt Report und JSON um eine Diff-Tabelle.
- `--memory-limit-mb N` setzt im Worker ein Speicherlimit (`RLIMIT_AS`, nur POSIX).
- `--cpu-limit-sec N` setzt im Worker ein CPU-Zeitlimit (`RLIMIT_CPU`, nur POSIX).
- `--no-isolation` rechnet direkt im Hauptprozess ohne Worker und ohne Timeout (nur zum Debuggen); `--jobs` wird dann ignoriert.
- `--worker-traceback` speichert bei Worker-Fehlern den vollständigen Python-Traceback im JSON-Feld `error`.
- `--help` zeigt praktische Beispiele für typische Läufe.
- `--profile unbalanced` erzeugt Testzahlen mit einem kleinen Faktor (etwa 1/3 der Bits) und einem großen Faktor.
- `--input-csv PFAD` liest eigene Testzahlen aus einer CSV-Datei: erste Spalte oder eine Kopfzeile mit Spalte `n`. Jede Zeile braucht eine ganze Zahl `n >= 4`; leere Dateien, ungültige Werte und Duplikate brechen mit Exit-Code 2 ab. Das Profil heißt dann `csv`.
- Die Native-Bibliothek wird beim Start vorgeladen; `latest.json` weist Ladezeit (`native_load_sec`), Version/Fingerprint (`native_library`) und Algorithmus-Importzeit (`algorithm_import_sec`) getrennt aus.
- Der Python-QS vergrößert sein Siebintervall bis 65536 und dokumentiert Grenzen sowie Messwerte (`last_stats`) in `algorithms/quadratic_sieve.py`.
- `--dataset-cache DIR` speichert erzeugte Testserien als JSON in `DIR` und nutzt sie bei gleichen Parametern wieder.
- Der Worker nutzt weiterhin `multiprocessing.Queue`: gemessen 42,0 µs/Nachricht gegen 23,0 µs/Nachricht mit `SimpleQueue` (2000 Paare, Python 3.13, arm macOS). `SimpleQueue` hat aber kein Timeout, kein `get_nowait()` und kein `cancel_join_thread()`.
- Der `spawn`-Pfad braucht den `if __name__ == "__main__": main()`-Wächter in `benchmarks/runner.py`; ein Spawn-Test in `tests/test_algorithms.py` prüft den Worker-Roundtrip.
- `pollard_rho` nutzt standardmäßig eine Batch-Größe von 128; `PollardRhoFactorizer(batch_size=...)` erlaubt andere Werte. Messwerte und Fehlschlag-Ursachen von `pollard_p1`/`williams_p1` stehen in den Modul-Docstrings.

### Report-Symbole

| Symbol | Bedeutung |
|---|---|
| ✅ | Alle Beispiele sind ok. |
| ⚠️ | Nur ein Teil der Beispiele ist ok. |
| ⏱️ | Timeout. |
| ❌ | failed oder error. |

### Beschleunigung

Der Preset-Lauf `quick` (`32,40,48,56` Bit, `balanced`, Timeout 12 s, 3 Samples)
brauchte vorher etwa 19 s. Mit wiederverwendetem Arbeitsprozess und
Wheel-510510-Trial-Division braucht er bei ruhigem Rechner etwa 3,4 s. Das sind
rund 82 % weniger Wanduhrzeit bei gleichen Ergebnissen.

### Fehlerbehebung

- **Native-Bibliothek fehlt oder kein g++**: Baue `native/libfast_factor.so` mit dem Befehl oben oder installiere g++. Ohne C++-Bibliothek schlagen C++-Algorithmen mit einer klaren Meldung fehl; Python-Algorithmen laufen weiter.
- **Eingabefehler, Exit-Code 2**: Prüfe `--bits` (ab 16), `--timeout` (> 0), `--samples` (>= 1), doppelte `--algorithms` und unbekannte Presets. Die Meldung auf `stderr` nennt das falsche Argument.
- **Worker startet neu oder Timeout**: `worker_restarts` und `worker_restart_reasons` in `latest.json` zeigen die Ursache. Erhöhe `--timeout`, prüfe `--memory-limit-mb`/`--cpu-limit-sec` oder nutze für Debugging `--no-isolation`.
- **`--repeat` oder `--interactive` abgelehnt**: Beide Optionen brauchen `--demo-2048`.
- **Cache-Datei beschädigt**: Eine ungültige Datei unter `--dataset-cache DIR` wird ignoriert und neu erzeugt. Ein passender Cache-Schlüssel wird bei gleichen Parametern wiederverwendet.
- **Windows oder fehlende POSIX-Funktionen**: Der Worker nutzt dort `spawn` statt `fork`. `--memory-limit-mb`, `--cpu-limit-sec` und die 2048-Demo-Timer sind nur auf POSIX verfügbar.
- **Farbausgabe fehlt**: Im Terminal gilt `--color auto`; mit `--color always` erzwingst du Farben, `NO_COLOR` schaltet sie ab. Unter Windows fehlen ggf. ANSI-Farben im alten Terminal.
- **Tests oder JSON-Encoder fehlen**: Installiere die Abhängigkeiten mit `python3 -m pip install -r requirements-dev.txt` (Tests) oder `python3 -m pip install -r requirements.txt` (nur Laufzeit). `orjson` ist optional; ohne es nutzt der Runner die Standardbibliothek.
- **Messwerte schwanken**: Nutze `--jobs 1` für Einzelmessungen auf ruhigem Rechner. `--jobs` über 1 markiert der Report als `parallel`.

### Lizenz und Ressourcen

- Im Repository liegt keine `LICENSE`-Datei. Kläre die Nutzungsrechte mit dem Eigentümer des Repositories, bevor du den Code weiterverwendest.
- Das Projekt nutzt nur freie Software und die GitHub-Actions-Free-Stufe. Es gibt keine kostenpflichtigen APIs oder Dienste.
- Benchmarks brauchen lokale CPU-Zeit und Arbeitsspeicher. `--jobs`, `--memory-limit-mb` und `--cpu-limit-sec` begrenzen oder verteilen die Last.
- Die native C++-Engine ist für Eingaben bis 250 Bit ausgelegt. Der 2048-Bit-Labortest nutzt künstliche nahe Primzahlen und sagt nichts über reguläre RSA-2048-Schlüssel aus.
- Der optionale JSON-Cache (`--dataset-cache`) und die Ergebnisdateien liegen nur lokal im gewählten Verzeichnis.

### Dateien

- `benchmarks/runner.py`: CLI, Ablaufsteuerung, Worker-Prozess, `--worker`-Server-Modus, JSON- und Markdown-Ausgabe.
- `benchmarks/worker.py`: Worker-Schleife, Messung, Limits und Demo-Timer.
- `benchmarks/log.py`: Logging-Setup für `--quiet`/`--verbose`.
- `benchmarks/benchmark_diff.py`: Diff gegen eine Baseline und Regressionswarnungen für PR-Kommentare.
- `benchmarks/reporting.py`: Statistik, Formatierung und Berichte.
- `benchmarks/status.py`: gemeinsame Status-Konstanten für Runner, Worker und Vergleich.
- `benchmarks/dataset.py`: Testfall-Erzeugung und Primzahltest.
- `benchmarks/compare_runs.py`: Vergleich zweier Benchmark-JSON-Läufe.
- `benchmarks/demo_2048.txt`: gespeicherte 2048-Bit-Testzahlen.
- `algorithms/`: Baselines, Ideen, Vorlage und C++-Anbindung.
- `native/fast_factor.cpp`: C++20-Kern.
- `tests/`: Unit-Tests.
- `requirements.txt`: gepinnte Laufzeitabhängigkeit (`orjson`).
- `requirements-dev.txt`: gepinnte Entwicklungsabhängigkeiten (`pytest`, `ruff`, `mypy` und `requirements.txt`).
- `Makefile`: Ziele `install`, `install-dev`, `test`, `format`, `lint`, `typecheck`, `bench`, `guard`, `hooks`.
- `pyproject.toml`: Regeln für `ruff` und `mypy`.
- `scripts/install_hooks.sh`: installiert den lokalen Slop-Guard-Pre-Commit-Hook.
- `.github/ISSUE_TEMPLATE/new-idea.md`: Vorlage für neue Ideen.
- `.github/dependabot.yml`: monatliche, begrenzte Update-PRs für GitHub Actions und pip (Labels/Commit-Prefix).
- `.github/pull_request_template.md`: PR-Vorlage mit Test- und Slop-Checkliste.
- `CHANGELOG.md`: knappe Änderungsübersicht nach PRs.
- `Dockerfile`: reproduzierbare Umgebung mit g++ und Python-Abhängigkeiten.
- `.devcontainer/devcontainer.json`: Codespaces/VS Code Devcontainer auf Basis des Dockerfile.
- `scripts/generate_report.py`: reproduzierbarer Lauf für `REPORT.md` (fester Seed, ≥5 Samples).
- `REPORT.md`: generierter Benchmark-Bericht mit Messwerten und Umgebung.
- `README.en.md`: englische Fassung der README.
- `IDEAS.md`: Liste der Verbesserungsideen.

### Neue CLI-Optionen (Runde 2)

- `--list-profiles` zeigt alle Profile mit Beschreibung und beendet vor der Messung.
- `--list-presets` zeigt alle Presets (`quick`, `standard`, `extreme`) mit Bitlängen und beendet vor der Messung.
- `--fail-fast` bricht die Serie nach dem ersten Timeout ab (serielle Läufe).
- `--output-dir` akzeptiert `~` und lehnt einen Pfad ab, der keine Datei sein darf: Zeigt er auf eine Datei, endet der Runner mit Exit-Code 2.
- `--compare` akzeptiert auch einen Ordner; dann liest der Runner `latest.json` in diesem Ordner.
- `--json-only` schreibt nur `latest.json` (und mit `--csv` die CSV), aber keinen Markdown-Report.
- `--max-failed-rows N` begrenzt die Zeilen der Fehler-Tabelle (Standard: 20); weitere Fälle fasst eine Hinweiszeile zusammen.
- `--leaderboard-top N` zeigt nur die ersten N Leaderboard-Zeilen. `--max-failed-rows` und `--leaderboard-top` müssen mindestens 1 sein.
- `--jobs > 1` zusammen mit `--no-isolation` gibt eine Warnung aus und rechnet im Hauptprozess.
- `--worker` lässt sich nicht mit `--dry-run`, `--demo-2048`, `--repeat` oder `--interactive` kombinieren. Eine ungültige Anfrage beantwortet der Worker-Server mit `ok: false`, der Anfrage-`id` und einem `error`-Text.
- `RSAKNACKER_LANG=de|en` setzt die Standard-Report-Sprache, wenn `--lang` fehlt; andere Werte fallen auf `de` zurück.
- `latest.json` enthält jetzt `status_counts` mit allen vier Status. Die Report-Fußzeile zeigt `Erzeugt: ...` in UTC; der Report-Parameter `generated_at` macht den Report deterministisch.

| Profil | Beschreibung |
|---|---|
| `balanced` | Zwei ungefähr gleich große Primzahlen. |
| `close_primes` | Zwei Primzahlen mit kleinem Abstand (gut für Fermat). |
| `smooth` | `p - 1` ist ein Produkt kleiner Primzahlen (gut für p-1). |
| `unbalanced` | Ein kleiner Primfaktor (etwa 1/3 der Bits) und ein großer. |

### Umgebungsvariablen

- `NO_COLOR`: schaltet die Farbausgabe bei `--color auto` ab.
- `RSAKNACKER_LANG`: `de` oder `en` als Standard für `--lang`.
- `GITHUB_STEP_SUMMARY`: Datei für die Job-Summary; der Runner hängt den Markdown-Report einmal pro Lauf an.

### Fehlerbehebung Runde 2

- **`--output-dir` ist eine Datei**: `--output-dir` muss ein Ordner sein („not a file“). Zeigt der Pfad auf eine Datei, endet der Runner mit Exit-Code 2. `~` im Pfad wird expandiert.
- **`--compare` mit Ordner**: Ein Ordner wird als `latest.json` im Ordner gelesen. Fehlt die Datei, endet der Runner mit Exit-Code 2.
- **`--json-only` ohne Report**: Mit `--json-only` entsteht kein `summary.md`. Der Runner schreibt nur `latest.json` und mit `--csv` zusätzlich `results.csv`.

Die Liste offener Verbesserungen steht in [IDEAS.md](IDEAS.md).
