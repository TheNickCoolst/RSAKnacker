# RSAKnacker — 200 Ideen zur Verbesserung

Legende: `[ ]` = offen, `[x]` = in diesem Durchgang umgesetzt.
Die Nummern sind fest und werden nicht verschoben.

## A. Performance & Benchmark-Tempo (001–020)

- [x] 001 Fälle parallel auf mehreren Kernen rechnen und im Report als „parallel“ kennzeichnen (verfälscht Einzelmessungen)
- [x] 002 Trial-Division mit Rad 9699690 testen und Startkosten gegen Rechengewinn abwägen
- [x] 003 Trial-Division in C++ als Idee ergänzen, nicht als Baseline
- [x] 004 Native C++-Bibliothek beim Start vorladen und Ladezeit getrennt ausweisen
- [x] 005 Importzeit aller Algorithmen messen und in latest.json schreiben
- [x] 006 Batch-Größe im Rho-Batch-GCD systematisch messen
- [x] 007 Fermat um Lehman-Multiplikatoren als neue Idee ergänzen
- [x] 008 Python-ECM um Stufe 2 erweitern
- [x] 009 Pollard p-1 mit mehreren Basen laufen lassen
- [x] 010 Williams p+1 mit mehreren Startwerten laufen lassen
- [x] 011 Siebintervall im Python-QS vergrößern und messen
- [x] 012 GF(2)-Schritt im Python-QS vektorisieren
- [x] 013 Aufwärmlauf vor der Messung per --warmup anbieten
- [x] 014 CPU-Modell und Kernanzahl im Environment-Abschnitt genauer ausweisen
- [x] 015 Speicherbedarf pro Fall über das resource-Modul messen
- [x] 016 Median statt Mittelwert im Report anzeigen
- [x] 017 p50/p95-Perzentile im Report ausweisen
- [x] 018 Leaderboard alternativ nach maximalen Bits sortieren
- [x] 019 Mermaid-Diagramm für mehrere Profile gleichzeitig ausgeben
- [x] 020 Timeout-Fälle in der Tabelle getrennt zählen

## B. Worker & Isolation (021–040)

- [x] 021 Stilles `except Exception: pass` in `_WorkerProcess.stop` durch `contextlib.suppress` ersetzen
- [x] 022 Neustarts des Arbeitsprozesses zählen und in latest.json ausweisen
- [x] 023 Test: toter Worker liefert `error` und der nächste Fall startet einen neuen Worker
- [x] 024 Neustartgrund (timeout/crash) getrennt ausweisen
- [x] 025 Task-ID im Worker-Protokoll nutzen, um späte Antworten zu erkennen
- [x] 026 Alte Restantworten in der Ergebnis-Queue nach Neustart verwerfen
- [x] 027 Startzeit des Workers messen und ausweisen
- [x] 028 Worker vor dem ersten Fall aufwärmen (Algorithmen laden)
- [x] 029 SIGTERM im Worker sauber behandeln
- [x] 030 Speicher- und CPU-Limits im Worker setzen
- [x] 031 Test: POSIX nutzt den fork-Kontext, Windows den spawn-Kontext
- [x] 032 Schalter --no-isolation für Debugging ergänzen
- [x] 033 Traceback bei Worker-Fehlern optional im JSON speichern
- [x] 034 Test: Nach Worker-Neustart bleibt kein Kindprozess zurück
- [x] 035 Server-Modus mit einem Worker für mehrere CLI-Aufrufe
- [x] 036 SimpleQueue gegen die aktuelle Queue-Konfiguration messen
- [x] 037 Prüfen, ob der spawn-Pfad einen `__main__`-Wächter braucht
- [ ] 038 Worker-Pfad auf Windows testen
- [x] 039 Strg+C in der Warteschleife sauber behandeln
- [x] 040 Worker-Abbruch beschleunigen, wenn der Prozess schon beendet ist

## C. CLI & Eingabevalidierung (041–060)

- [x] 041 Ungültige --bits-Angabe mit klarer Meldung und Exit-Code 2 ablehnen
- [x] 042 Leere --bits-Liste ablehnen
- [x] 043 --bits kleiner als 16 ablehnen
- [x] 044 --timeout kleiner oder gleich 0 ablehnen
- [x] 045 --samples kleiner als 1 ablehnen
- [x] 046 --version ausgeben
- [x] 047 Doppelte Bitgrößen deduplizieren und aufsteigend sortieren
- [x] 048 Doppelte Algorithmusnamen in --algorithms ablehnen
- [x] 049 Test: Komma- und Leerzeichen-Toleranz bei --bits und --algorithms
- [x] 050 Hilfe-Text um Beispiele erweitern
- [x] 051 --list-algorithms mit Name, Kategorie und Beschreibung ergänzen
- [x] 052 Exit-Code 2 bei Eingabefehlern in der README dokumentieren
- [x] 053 --dry-run: Suite erzeugen und anzeigen, ohne zu messen
- [x] 054 Eingaben aus einer Datei lesen (--bits-file)
- [x] 055 Presets per Name aufrufen (--preset quick)
- [x] 056 Test: unbekannter Algorithmus nennt alle verfügbaren Namen
- [x] 057 --quiet für weniger Terminal-Ausgabe
- [x] 058 Fortschrittsanzeige „Fall x von y“
- [x] 059 Fehlermeldung bei --repeat/--interactive ohne --demo-2048 bleibt klar
- [x] 060 Test: --demo-2048 überschreibt --bits, --profile und --algorithms

## D. Report & Ausgabe (061–080)

- [x] 061 Runner-Version in JSON und Report ausweisen
- [x] 062 Test: Leaderboard ohne Erfolge stürzt nicht ab
- [x] 063 Legende der Symbole ✅ ⏱️ ❌ ⚠️ im Report ergänzen
- [x] 064 Einheitliche Dezimalstellen in Tabellen
- [x] 065 Abschnitt „Fehlgeschlagene Fälle“ mit Fehlermeldung anzeigen
- [x] 066 Test: leere Ergebnisliste erzeugt gültigen Report
- [x] 067 Timeouts je Algorithmus im Report zählen
- [x] 068 CSV-Export der Ergebnisse anbieten
- [x] 069 schema_version im JSON ergänzen
- [x] 070 Option für kompaktes latest.json
- [x] 071 Zusammenfassung der Status-Zählung im Report-Kopf
- [x] 072 Report-Sprache Deutsch/Englisch wählbar
- [x] 073 Mermaid-Diagramm für Timeout-Zählung
- [x] 074 Test: Report enthält Legende und Version
- [x] 075 Leere Zeilen am Reportende entfernen
- [x] 076 Profil-Spalte im Report klar benennen
- [x] 077 Große n-Werte in Fehlerlisten kürzen (Anfang und Ende)
- [x] 078 Farbige Terminal-Ausgabe optional
- [x] 079 GITHUB_STEP_SUMMARY nur einmal pro Lauf schreiben
- [x] 080 Vergleich zweier Läufe im Report (Diff)

## E. Dataset & Testfall-Erzeugung (081–100)

- [x] 081 generate_suite: samples < 1 ablehnen
- [x] 082 generate_suite: leere Bitliste ablehnen
- [x] 083 Test: samples = 0 wirft ValueError
- [x] 084 Test: leere Bitliste wirft ValueError
- [x] 085 Test: bits < 16 wirft ValueError
- [x] 086 Test: bits < 16 in generate_suite wirft ValueError
- [x] 087 Miller-Rabin-Basen für >64 Bit dokumentieren
- [x] 088 Test: is_probable_prime für 0, 1 und negative Zahlen
- [x] 089 Test: verify_factors lehnt Bool-Werte ab
- [x] 090 Test: close_primes hält die Mindestdistanz ein
- [x] 091 Seed-Format im Docstring von generate_suite dokumentieren
- [x] 092 Test: Ergebnis von generate_suite ist ein RSACase mit p und q
- [x] 093 Profil „unbalanced“ vorschlagen
- [x] 094 Import eigener Testzahlen aus CSV
- [x] 095 Fortschritt beim Erzeugen vieler Fälle anzeigen
- [x] 096 Generierte Fälle zwischenspeichern
- [x] 097 Kleinere Primzahlsiebung vor Miller-Rabin testen
- [x] 098 Test: Profil „all“ liefert Reihenfolge balanced, close_primes, smooth
- [x] 099 Test: generate_suite mit verschiedenen Seeds liefert verschiedene Fälle
- [x] 100 Test: sehr große Bits (>= 128) erzeugen Produkt mit genau der Bitlänge

## F. Algorithmen & Korrektheit (101–120)

- [x] 101 Test: trial_division für 1, 2, 3, 4, Primzahlen und Quadrate
- [x] 102 Test: trial_division für Produkte zweier Primzahlen über der Wheel-Grenze
- [x] 103 Radgröße als Konstante exportieren
- [x] 104 Modul-Docstring in trial_division mit Rad-Erklärung ergänzen
- [x] 105 Test: _build_wheel mit leerer Primliste
- [x] 106 Test: fermat auf Quadratzahlen
- [x] 107 Test: pollard_rho gibt None für Primzahlen zurück
- [x] 108 Iterations- und Zeitgrenzen in ecm dokumentieren
- [x] 109 Speicherbedarf im Python-QS prüfen
- [x] 110 Fehlschläge von williams_p1 untersuchen
- [x] 111 Fehlschläge von pollard_p1 untersuchen
- [x] 112 Fehlermeldung der Native-Bibliothek bei fehlendem Compiler ergänzen
- [x] 113 Version/Fingerprint der Native-Bibliothek ins JSON
- [x] 114 Test: jeder registrierte Algorithmus hat einen Schlüssel gleich seinem name
- [x] 115 Test: jeder Algorithmus hat eine nichtleere Beschreibung
- [x] 116 Test: Kategorie ist nur „baseline“ oder „idea“
- [x] 117 Test: trial_division liefert Faktoren mit p <= q
- [x] 118 Ideen-Template prüfen und aktualisieren
- [x] 119 Test: verify_factors akzeptiert Liste und Tupel, lehnt andere Längen ab
- [x] 120 Test: alle Algorithmen laufen auf Primzahlen ohne Absturz

## G. Tests & Qualitätssicherung (121–140)

- [x] 121 Test: --list-algorithms listet alle 19 Namen
- [x] 122 Test: --version gibt die Version aus
- [x] 123 Test: ungültige --bits führen zu Exit-Code 2
- [x] 124 Test: --timeout 0 führt zu Exit-Code 2
- [x] 125 Test: --samples 0 führt zu Exit-Code 2
- [x] 126 Test: Worker-Neustartzähler steigt nach Timeout
- [x] 127 Test: Bits werden dedupliziert und sortiert
- [x] 128 Test: Report enthält Status-Zusammenfassung
- [x] 129 Test: JSON enthält schema_version und runner_version
- [x] 130 Test: Worker-Neustart hinterlässt keinen Kindprozess
- [x] 131 Test: --list-algorithms beendet vor der Messung
- [x] 132 Test: Abdeckung der Registry gegen unbekannte Namen
- [x] 133 Test-Abdeckung mit coverage messen
- [x] 134 Testdauer mit pytest --durations prüfen
- [x] 135 Konftest für gemeinsame Fixtures
- [ ] 136 Tests auf Windows ausführen
- [x] 137 Tests unter Python 3.12 und 3.13 laufen lassen
- [x] 138 Mutationstest für verify_factors
- [x] 139 Testdaten für demo_2048 prüfen (Länge, Bitlänge, Primzahlen)
- [x] 140 Test: demo_2048.txt enthält nur 2048-Bit-Zahlen

## H. Dokumentation & Verständlichkeit (141–160)

- [x] 141 README: Abschnitt „Lokal ausführen“ mit Kurzbefehl
- [x] 142 README: Testbefehl dokumentieren
- [x] 143 README: Build-Befehl der Native-Bibliothek dokumentieren
- [x] 144 README: slop_guard-Befehl dokumentieren
- [x] 145 README: CLI-Prüfungen dokumentieren (Bits >= 16, Timeout > 0, Samples >= 1, doppelte Bits)
- [x] 146 README: --list-algorithms und --version dokumentieren
- [x] 147 README: Legende der Report-Symbole erklären
- [x] 148 README: Architekturüberblick ergänzen
- [x] 149 README: Beispielausgabe eines quick-Laufs zeigen
- [x] 150 README: Zeitgewinn 19 s auf ~3,4 s dokumentieren
- [x] 151 README: Fehlerbehebungshinweise ergänzen
- [x] 152 README: Lizenz und Ressourcenhinweis ergänzen
- [x] 153 README: Dateiliste des Repos ergänzen
- [x] 154 README: Verweis auf IDEAS.md
- [x] 155 Docstring von build_markdown_report ergänzen
- [x] 156 Typhinweise in _write_results prüfen
- [x] 157 Kommentare für das JSON-Schema ergänzen
- [x] 158 README auf Rechtschreibung prüfen
- [x] 159 CHANGELOG.md anlegen
- [x] 160 README: englische Fassung anlegen

## I. CI/CD & Werkzeuge (161–180)

- [x] 161 Workflow: Test-Job auch bei push auf main ausführen
- [x] 162 Workflow: Python-Versionsmatrix im Test-Job
- [x] 163 Workflow: pip-Cache nutzen
- [x] 164 Workflow: Native-Bibliothek als Artefakt speichern
- [x] 165 Workflow: Benchmark-Ergebnis als PR-Kommentar schreiben
- [x] 166 Workflow: Warnung bei Leistungs-Regression
- [x] 167 Workflow: Ergebnis-Diff gegen main veröffentlichen
- [x] 168 Workflow: Preset-Auswahl beim manuellen Start
- [x] 169 Workflow: Beispiel der Job-Summary dokumentieren
- [x] 170 Workflow: Rechte auf contents: read begrenzen (prüfen)
- [x] 171 Slop-Guard-Regeln dokumentieren
- [x] 172 Slop-Guard um Regel für zu lange Funktionen erweitern
- [x] 173 Slop-Guard als lokalen pre-commit-Hook nutzen
- [x] 174 Slop-Guard --json im CI auswerten
- [x] 175 Abhängigkeiten exakt pinnen
- [x] 176 requirements-dev.txt abtrennen
- [x] 177 Makefile mit test/bench/guard
- [x] 178 Skript für lokalen Vergleich zweier Läufe
- [x] 179 Dockerfile für reproduzierbare Läufe
- [x] 180 devcontainer für Codespaces

## J. Struktur & Wartbarkeit (181–200)

- [x] 181 IDEAS.md als Planungsdatei anlegen
- [x] 182 IDEAS.md nach jedem Durchgang aktualisieren
- [x] 183 .gitignore um lokale Scratch-Ordner erweitern
- [x] 184 runner.py in kleinere Module aufteilen
- [x] 185 Typannotationen mit mypy prüfen
- [x] 186 Lint mit ruff einführen
- [x] 187 Formatierung mit ruff format vereinheitlichen
- [x] 188 Tote Hilfsfunktionen suchen
- [x] 189 Duplizierten Code in Report-Funktionen reduzieren
- [x] 190 Status-Zeichenketten als Konstanten zentralisieren
- [x] 191 Fehlermeldungen einheitlich auf Englisch
- [x] 192 Logging-Modul statt print im Runner
- [x] 193 API-Docstrings für öffentliche Funktionen
- [x] 194 Beispiele im Ideen-Template ergänzen
- [x] 195 Architekturdiagramm erstellen
- [x] 196 README ins Englische übersetzen
- [x] 197 Issue-Vorlage für neue Ideen
- [x] 198 Pull-Request-Vorlage mit Test-Checkliste
- [x] 199 Dependabot für Abhängigkeiten aktivieren
- [x] 200 Abschlussbericht mit Vorher/Nachher-Messwerten

## K. CLI & Eingabe II (201–215)

- [x] 201 `--list-profiles` listet alle Profile mit Beschreibung und beendet vor der Messung
- [x] 202 `--list-presets` listet alle Presets mit Bitlängen und beendet vor der Messung
- [x] 203 `--fail-fast` bricht die Serie nach dem ersten Timeout ab
- [x] 204 `--output-dir` expandiert `~` im Pfad
- [x] 205 `--output-dir` lehnt eine vorhandene Datei mit Exit-Code 2 ab
- [x] 206 `RSAKNACKER_LANG=de|en` setzt die Standard-Report-Sprache
- [x] 207 `--compare` akzeptiert einen Ordner mit `latest.json`
- [x] 208 `--jobs > 1` mit `--no-isolation` gibt eine Warnung aus
- [x] 209 `--max-failed-rows` muss mindestens 1 sein
- [x] 210 `--leaderboard-top` muss mindestens 1 sein
- [x] 211 Test: `--dry-run` schreibt keine Ergebnisdateien
- [x] 212 Test: `--list-profiles` beendet vor der Messung
- [x] 213 Test: `--list-presets` beendet vor der Messung
- [x] 214 Test: `--fail-fast` bricht nach dem ersten Timeout ab
- [x] 215 Test: `--worker` lehnt `--dry-run` ab

## L. Report & Ausgabe II (216–230)

- [x] 216 JSON: `status_counts` im Payload
- [x] 217 Report-Fußzeile mit Erzeugungszeit in UTC
- [x] 218 `generated_at`-Parameter für deterministische Reports
- [x] 219 `--max-failed-rows N` begrenzt die Fehler-Tabelle mit Hinweiszeile
- [x] 220 `--leaderboard-top N` begrenzt die Leaderboard-Zeilen
- [x] 221 `--json-only` schreibt nur JSON (und CSV auf Wunsch)
- [x] 222 Test: `build_csv` schreibt die Kopfzeile auch ohne Ergebnisse
- [x] 223 Test: `_status_counts` füllt fehlende Status mit 0
- [x] 224 Test: `_shorten_error` kürzt lange Zahlen
- [x] 225 Test: Timeout-Zelle zeigt `>Xs` und Anzahl
- [x] 226 Test: Leaderboard zeigt BASE- und IDEA-Badges
- [x] 227 Test: Report endet mit genau einem Zeilenumbruch
- [x] 228 Test: `generated_at` erscheint auch im Header
- [x] 229 Test: englischer Report enthält `Generated:`
- [x] 230 Test: `--json-only` mit `--csv` schreibt JSON und CSV, aber kein `summary.md`

## M. Dataset & Algorithmen II (231–255)

- [x] 231 `PROFILES`-Dict mit Beschreibungen in `dataset.py`
- [x] 232 Fehlermeldung bei unbekanntem Profil nennt alle Profilnamen aus `PROFILES`
- [x] 233 Test: Carmichael-Zahlen werden von `is_probable_prime` abgelehnt
- [x] 234 Test: Mersenne-Primzahlen werden akzeptiert
- [x] 235 Test: `_next_prime` liefert die nächste Primzahl
- [x] 236 Test: Profil `all` liefert 4 × Bits × Samples Fälle
- [x] 237 Test: Cache-Schlüssel ignoriert die Reihenfolge der Bits
- [x] 238 Test: Cache-Schlüssel ändert sich mit Profil und Seed
- [x] 239 Test: `load_cached_suite` lehnt einen falschen Schlüssel ab
- [x] 240 `STAGE2_FACTOR = 10` in `ecm.py` exportiert
- [x] 241 Test: `WHEEL_SIZE` ist das Produkt der Rad-Primzahlen
- [x] 242 `BASES`/`BOUNDS` in `pollard_p1.py` öffentlich exportiert (alte Aliasse bleiben)
- [x] 243 `SEED_VALUES`/`BOUNDS` in `williams_p_plus_1.py` öffentlich exportiert (alte Aliasse bleiben)
- [x] 244 Test: Lehman faktorisiert Quadratzahlen
- [x] 245 Test: Trial-Division liefert Faktoren mit `p <= q`
- [x] 246 Test: `_run_native` lehnt Bool, Zahlen < 4, negative, Prim- und zu große Zahlen ab
- [x] 247 Test: `native_status` enthält alle erwarteten Schlüssel
- [x] 248 Test: `_MODE_MAP` deckt alle nativen Modi ohne doppelte IDs ab
- [x] 249 Test: `verify_factors` akzeptiert große Produkte
- [x] 250 Test: `IMPORT_TIME_SEC` ist endlich und nicht negativ
- [x] 251 Test: `get_algorithms("")` liefert alle Algorithmen
- [x] 252 Test: `get_algorithms` toleriert Leerzeichen nach Kommas
- [x] 253 Test: `verify_factors(4, (2, 2))` ist gültig, `(0, 0)` nicht
- [x] 254 Test: `STATUSES` enthält genau vier Status
- [x] 255 Test: `PROFILES`-Reihenfolge entspricht der Reihenfolge von Profil `all`

## N. Worker & Zuverlässigkeit II (256–268)

- [x] 256 Test: `_peak_rss_kb` liefert `int` oder `None`
- [x] 257 Test: `_measure` meldet `failed` bei ungültigem Ergebnis
- [x] 258 Test: `_apply_worker_limits(None, None)` ist ein No-Op
- [x] 259 Test: `format_worker_error` kurz und mit Traceback
- [x] 260 Test: `_get_mp_context` liefert einen MP-Kontext
- [x] 261 Test: `_worker_sigterm` wirft `_WorkerStop`
- [x] 262 Test: `_parse_worker_request` lehnt ungültige Anfragen ab
- [x] 263 Test: `_parse_worker_request` nutzt das Standard-Timeout
- [x] 264 Test: `_WorkerProcess.startup_sec` ist positiv und wird gesammelt
- [x] 265 Test: `--worker` überspringt leere Eingabezeilen
- [x] 266 Test: `--worker` nutzt `--timeout` als Standard-Timeout
- [x] 267 Test: `_demo_expired` wirft `TimeoutError`
- [x] 268 Test: `_parse_worker_request` lehnt Bool als Timeout ab

## O. Tests & Qualität II (269–284)

- [x] 269 Test: bestehende Repo-Prüfung überspringt `.venv`
- [x] 270 Test: alle Workflow-Aktionen nutzen gültige Version-Tags
- [x] 271 Test: Makefile enthält alle Ziele inklusive `list`
- [x] 272 Test: `.gitignore` ignoriert `/results/`
- [x] 273 Test: `CHANGELOG.md` nennt Runde 2 und Ideen 201–300
- [x] 274 Test: `Dockerfile` nutzt `python:3.12` und `g++`
- [x] 275 Test: `requirements.txt` pinnt `orjson` exakt
- [x] 276 Test: `requirements-dev.txt` bindet `requirements.txt` ein und pinnt exakt
- [x] 277 Test: `pyproject.toml` nutzt Zeilenlänge 120
- [x] 278 Test: Slop-Guard erkennt `silent-except`
- [x] 279 Test: Slop-Guard erkennt `bare-except`
- [x] 280 Test: Slop-Guard erkennt `debug-leftover`
- [x] 281 Test: Slop-Guard erkennt `hardcoded-secret`
- [x] 282 Test: Slop-Guard erkennt unsichere Workflow-Angaben
- [x] 283 Test: `# slop-ignore` unterdrückt einen Befund
- [x] 284 Test: `--files` meldet Fehler mit Exit-Code 1

## P. Doku & Tooling II (285–300)

- [x] 285 README: neue CLI-Flags dokumentieren
- [x] 286 README: Umgebungsvariablen `NO_COLOR`, `RSAKNACKER_LANG`, `GITHUB_STEP_SUMMARY` dokumentieren
- [x] 287 README: Worker-Server-Hinweis zu `--dry-run` und Fehlerantworten
- [x] 288 README: Fehlerbehebung für `--output-dir`-Datei und `--compare`-Ordner
- [x] 289 README: Profilliste mit Beschreibung
- [x] 290 README.en: neue CLI-Flags und Umgebungsvariablen
- [x] 291 README.en: Profilliste mit Beschreibung
- [x] 292 CHANGELOG: Eintrag für Runde 2
- [x] 293 CLI_EXAMPLES um neue Optionen erweitert
- [x] 294 Makefile: Ziel `list` für `--list-algorithms`
- [x] 295 Test: `--help` nennt die neuen Flags
- [x] 296 Test: README nennt alle neuen Flags
- [x] 297 Test: README.en nennt alle neuen Flags
- [x] 298 Test: CHANGELOG nennt die neuen Features
- [x] 299 Test: Makefile enthält das `list`-Ziel
- [x] 300 Test: beide READMEs verlinken auf IDEAS.md
