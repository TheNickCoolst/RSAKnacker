# RSAKnacker — 200 Ideen zur Verbesserung

Legende: `[ ]` = offen, `[x]` = in diesem Durchgang umgesetzt.
Die Nummern sind fest und werden nicht verschoben.

## A. Performance & Benchmark-Tempo (001–020)

- [x] 001 Fälle parallel auf mehreren Kernen rechnen und im Report als „parallel“ kennzeichnen (verfälscht Einzelmessungen)
- [ ] 002 Trial-Division mit Rad 9699690 testen und Startkosten gegen Rechengewinn abwägen
- [ ] 003 Trial-Division in C++ als Idee ergänzen, nicht als Baseline
- [ ] 004 Native C++-Bibliothek beim Start vorladen und Ladezeit getrennt ausweisen
- [ ] 005 Importzeit aller Algorithmen messen und in latest.json schreiben
- [ ] 006 Batch-Größe im Rho-Batch-GCD systematisch messen
- [ ] 007 Fermat um Lehman-Multiplikatoren als neue Idee ergänzen
- [ ] 008 Python-ECM um Stufe 2 erweitern
- [ ] 009 Pollard p-1 mit mehreren Basen laufen lassen
- [ ] 010 Williams p+1 mit mehreren Startwerten laufen lassen
- [ ] 011 Siebintervall im Python-QS vergrößern und messen
- [ ] 012 GF(2)-Schritt im Python-QS vektorisieren
- [ ] 013 Aufwärmlauf vor der Messung per --warmup anbieten
- [ ] 014 CPU-Modell und Kernanzahl im Environment-Abschnitt genauer ausweisen
- [ ] 015 Speicherbedarf pro Fall über das resource-Modul messen
- [x] 016 Median statt Mittelwert im Report anzeigen
- [x] 017 p50/p95-Perzentile im Report ausweisen
- [ ] 018 Leaderboard alternativ nach maximalen Bits sortieren
- [ ] 019 Mermaid-Diagramm für mehrere Profile gleichzeitig ausgeben
- [x] 020 Timeout-Fälle in der Tabelle getrennt zählen

## B. Worker & Isolation (021–040)

- [x] 021 Stilles `except Exception: pass` in `_WorkerProcess.stop` durch `contextlib.suppress` ersetzen
- [x] 022 Neustarts des Arbeitsprozesses zählen und in latest.json ausweisen
- [x] 023 Test: toter Worker liefert `error` und der nächste Fall startet einen neuen Worker
- [x] 024 Neustartgrund (timeout/crash) getrennt ausweisen
- [x] 025 Task-ID im Worker-Protokoll nutzen, um späte Antworten zu erkennen
- [x] 026 Alte Restantworten in der Ergebnis-Queue nach Neustart verwerfen
- [ ] 027 Startzeit des Workers messen und ausweisen
- [ ] 028 Worker vor dem ersten Fall aufwärmen (Algorithmen laden)
- [ ] 029 SIGTERM im Worker sauber behandeln
- [ ] 030 Speicher- und CPU-Limits im Worker setzen
- [ ] 031 Test: POSIX nutzt den fork-Kontext, Windows den spawn-Kontext
- [ ] 032 Schalter --no-isolation für Debugging ergänzen
- [ ] 033 Traceback bei Worker-Fehlern optional im JSON speichern
- [ ] 034 Test: Nach Worker-Neustart bleibt kein Kindprozess zurück
- [ ] 035 Server-Modus mit einem Worker für mehrere CLI-Aufrufe
- [ ] 036 SimpleQueue gegen die aktuelle Queue-Konfiguration messen
- [ ] 037 Prüfen, ob der spawn-Pfad einen `__main__`-Wächter braucht
- [ ] 038 Worker-Pfad auf Windows testen
- [ ] 039 Strg+C in der Warteschleife sauber behandeln
- [ ] 040 Worker-Abbruch beschleunigen, wenn der Prozess schon beendet ist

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
- [ ] 050 Hilfe-Text um Beispiele erweitern
- [x] 051 --list-algorithms mit Name, Kategorie und Beschreibung ergänzen
- [x] 052 Exit-Code 2 bei Eingabefehlern in der README dokumentieren
- [x] 053 --dry-run: Suite erzeugen und anzeigen, ohne zu messen
- [ ] 054 Eingaben aus einer Datei lesen (--bits-file)
- [x] 055 Presets per Name aufrufen (--preset quick)
- [x] 056 Test: unbekannter Algorithmus nennt alle verfügbaren Namen
- [x] 057 --quiet für weniger Terminal-Ausgabe
- [ ] 058 Fortschrittsanzeige „Fall x von y“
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
- [ ] 068 CSV-Export der Ergebnisse anbieten
- [x] 069 schema_version im JSON ergänzen
- [ ] 070 Option für kompaktes latest.json
- [x] 071 Zusammenfassung der Status-Zählung im Report-Kopf
- [ ] 072 Report-Sprache Deutsch/Englisch wählbar
- [ ] 073 Mermaid-Diagramm für Timeout-Zählung
- [x] 074 Test: Report enthält Legende und Version
- [x] 075 Leere Zeilen am Reportende entfernen
- [ ] 076 Profil-Spalte im Report klar benennen
- [x] 077 Große n-Werte in Fehlerlisten kürzen (Anfang und Ende)
- [ ] 078 Farbige Terminal-Ausgabe optional
- [ ] 079 GITHUB_STEP_SUMMARY nur einmal pro Lauf schreiben
- [ ] 080 Vergleich zweier Läufe im Report (Diff)

## E. Dataset & Testfall-Erzeugung (081–100)

- [x] 081 generate_suite: samples < 1 ablehnen
- [x] 082 generate_suite: leere Bitliste ablehnen
- [x] 083 Test: samples = 0 wirft ValueError
- [x] 084 Test: leere Bitliste wirft ValueError
- [x] 085 Test: bits < 16 wirft ValueError
- [x] 086 Test: bits < 16 in generate_suite wirft ValueError
- [ ] 087 Miller-Rabin-Basen für >64 Bit dokumentieren
- [x] 088 Test: is_probable_prime für 0, 1 und negative Zahlen
- [x] 089 Test: verify_factors lehnt Bool-Werte ab
- [x] 090 Test: close_primes hält die Mindestdistanz ein
- [x] 091 Seed-Format im Docstring von generate_suite dokumentieren
- [x] 092 Test: Ergebnis von generate_suite ist ein RSACase mit p und q
- [ ] 093 Profil „unbalanced“ vorschlagen
- [ ] 094 Import eigener Testzahlen aus CSV
- [ ] 095 Fortschritt beim Erzeugen vieler Fälle anzeigen
- [ ] 096 Generierte Fälle zwischenspeichern
- [ ] 097 Kleinere Primzahlsiebung vor Miller-Rabin testen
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
- [ ] 108 Iterations- und Zeitgrenzen in ecm dokumentieren
- [ ] 109 Speicherbedarf im Python-QS prüfen
- [ ] 110 Fehlschläge von williams_p1 untersuchen
- [ ] 111 Fehlschläge von pollard_p1 untersuchen
- [ ] 112 Fehlermeldung der Native-Bibliothek bei fehlendem Compiler ergänzen
- [ ] 113 Version/Fingerprint der Native-Bibliothek ins JSON
- [x] 114 Test: jeder registrierte Algorithmus hat einen Schlüssel gleich seinem name
- [x] 115 Test: jeder Algorithmus hat eine nichtleere Beschreibung
- [x] 116 Test: Kategorie ist nur „baseline“ oder „idea“
- [x] 117 Test: trial_division liefert Faktoren mit p <= q
- [ ] 118 Ideen-Template prüfen und aktualisieren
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
- [ ] 130 Test: Worker-Neustart hinterlässt keinen Kindprozess
- [x] 131 Test: --list-algorithms beendet vor der Messung
- [ ] 132 Test: Abdeckung der Registry gegen unbekannte Namen
- [ ] 133 Test-Abdeckung mit coverage messen
- [ ] 134 Testdauer mit pytest --durations prüfen
- [ ] 135 Konftest für gemeinsame Fixtures
- [ ] 136 Tests auf Windows ausführen
- [ ] 137 Tests unter Python 3.12 und 3.13 laufen lassen
- [ ] 138 Mutationstest für verify_factors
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
- [ ] 148 README: Architekturüberblick ergänzen
- [ ] 149 README: Beispielausgabe eines quick-Laufs zeigen
- [x] 150 README: Zeitgewinn 19 s auf ~3,4 s dokumentieren
- [ ] 151 README: Fehlerbehebungshinweise ergänzen
- [ ] 152 README: Lizenz und Ressourcenhinweis ergänzen
- [x] 153 README: Dateiliste des Repos ergänzen
- [x] 154 README: Verweis auf IDEAS.md
- [x] 155 Docstring von build_markdown_report ergänzen
- [ ] 156 Typhinweise in _write_results prüfen
- [ ] 157 Kommentare für das JSON-Schema ergänzen
- [ ] 158 README auf Rechtschreibung prüfen
- [ ] 159 CHANGELOG.md anlegen
- [ ] 160 README: englische Fassung anlegen

## I. CI/CD & Werkzeuge (161–180)

- [ ] 161 Workflow: Test-Job auch bei push auf main ausführen
- [ ] 162 Workflow: Python-Versionsmatrix im Test-Job
- [ ] 163 Workflow: pip-Cache nutzen
- [ ] 164 Workflow: Native-Bibliothek als Artefakt speichern
- [ ] 165 Workflow: Benchmark-Ergebnis als PR-Kommentar schreiben
- [ ] 166 Workflow: Warnung bei Leistungs-Regression
- [ ] 167 Workflow: Ergebnis-Diff gegen main veröffentlichen
- [ ] 168 Workflow: Preset-Auswahl beim manuellen Start
- [ ] 169 Workflow: Beispiel der Job-Summary dokumentieren
- [ ] 170 Workflow: Rechte auf contents: read begrenzen (prüfen)
- [ ] 171 Slop-Guard-Regeln dokumentieren
- [ ] 172 Slop-Guard um Regel für zu lange Funktionen erweitern
- [ ] 173 Slop-Guard als lokalen pre-commit-Hook nutzen
- [ ] 174 Slop-Guard --json im CI auswerten
- [ ] 175 Abhängigkeiten exakt pinnen
- [ ] 176 requirements-dev.txt abtrennen
- [ ] 177 Makefile mit test/bench/guard
- [ ] 178 Skript für lokalen Vergleich zweier Läufe
- [ ] 179 Dockerfile für reproduzierbare Läufe
- [ ] 180 devcontainer für Codespaces

## J. Struktur & Wartbarkeit (181–200)

- [x] 181 IDEAS.md als Planungsdatei anlegen
- [x] 182 IDEAS.md nach jedem Durchgang aktualisieren
- [x] 183 .gitignore um lokale Scratch-Ordner erweitern
- [ ] 184 runner.py in kleinere Module aufteilen
- [ ] 185 Typannotationen mit mypy prüfen
- [ ] 186 Lint mit ruff einführen
- [ ] 187 Formatierung mit ruff format vereinheitlichen
- [ ] 188 Tote Hilfsfunktionen suchen
- [ ] 189 Duplizierten Code in Report-Funktionen reduzieren
- [ ] 190 Status-Zeichenketten als Konstanten zentralisieren
- [ ] 191 Fehlermeldungen einheitlich auf Englisch
- [ ] 192 Logging-Modul statt print im Runner
- [ ] 193 API-Docstrings für öffentliche Funktionen
- [ ] 194 Beispiele im Ideen-Template ergänzen
- [ ] 195 Architekturdiagramm erstellen
- [ ] 196 README ins Englische übersetzen
- [ ] 197 Issue-Vorlage für neue Ideen
- [ ] 198 Pull-Request-Vorlage mit Test-Checkliste
- [ ] 199 Dependabot für Abhängigkeiten aktivieren
- [ ] 200 Abschlussbericht mit Vorher/Nachher-Messwerten
