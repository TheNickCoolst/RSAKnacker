# 🔐 RSAKnacker — RSA Factorization Benchmark & Research Lab

Ein modulares Benchmark- und Experimentier-Labor, um mit **GitHub Actions** reproduzierbar zu messen, wie lange aktuelle RSA-Faktorisierungsalgorithmen für verschiedene Bitlängen brauchen — und um **eigene neue Ideen** direkt dagegen antreten zu lassen.

## 🎯 Ziel des Projekts

1. **Baseline messen:** Reproduzierbare Benchmarks auf festen RSA-Moduli (`N = p * q`) über steigende Bitlängen (z. B. 32, 40, 48, 56, 64, 72, 80+ Bit).
2. **Neue Ideen testen:** Eigene Faktorisierungs-Ideen als einfaches Python-Modul in `algorithms/` ablegen und automatisch gegen die Baselines vergleichen.
3. **GitHub Actions Auswertung:** Jeder Lauf erzeugt eine übersichtliche Vergleichstabelle direkt in der **GitHub Actions Job Summary** inklusive Laufzeiten, Erfolgsrate und Speedup.

## 📂 Projektstruktur

```text
RSAKnacker/
├── .github/workflows/
│   └── rsa-benchmark.yml        # GitHub Actions Workflow (manuell & bei Push)
├── algorithms/
│   ├── __init__.py              # Zentrale Registry aller Algorithmen
│   ├── base.py                  # Basis-Interface für neue Ideen
│   ├── trial_division.py        # Baseline 1: Probedivision (6k ± 1)
│   ├── fermat.py                # Baseline 2: Fermat-Faktorisierung
│   ├── pollard_rho.py           # Baseline 3: Pollard-Rho (Brent + Batch-GCD)
│   ├── pollard_p1.py            # Baseline 4: Pollard p-1
│   ├── quadratic_sieve.py       # Baseline 5: Quadratisches Sieb (Subexponentiell)
│   └── custom_idea_template.py  # Vorlage für eigene neue Cracking-Ideen
├── benchmarks/
│   ├── dataset.py               # Deterministischer RSA-Schlüsselgenerator
│   └── runner.py                # Benchmark-Engine mit Timeout & Markdown-Report
├── tests/
│   └── test_algorithms.py       # Korrektheits-Tests für alle Algorithmen
└── requirements.txt
```

## 🚀 Benchmark auf GitHub Actions starten

1. Öffne im Repository den Tab **Actions**.
2. Wähle den Workflow **RSA Factorization Benchmark**.
3. Klicke auf **Run workflow** und stelle bei Bedarf die Parameter ein:
   - `bits`: Bitlängen, z. B. `32,40,48,56,64` (oder höher für Härtetests)
   - `algorithms`: `all` oder einzelne Algorithmen, z. B. `pollard_rho,quadratic_sieve`
   - `profile`: `balanced` (Standard-RSA), `close_primes` (nahe Primzahlen) oder `all`
   - `timeout`: Maximale Sekunden pro Testfall (Standard: `15`)
   - `samples`: Anzahl RSA-Moduli pro Bitlänge (Standard: `3`)

Nach dem Lauf findest du die komplette Auswertung direkt in der **Workflow Summary** sowie als JSON/Markdown-Artefakt.

## 💡 Eigene Idee hinzufügen (in 2 Minuten)

1. Kopiere `algorithms/custom_idea_template.py` zu z. B. `algorithms/meine_idee.py`.
2. Implementiere die Methode `factor(self, n: int) -> tuple[int, int] | None`.
3. Registriere deine Klasse in `algorithms/__init__.py` im `ALGORITHMS`-Dictionary.
4. Pushe auf `main` oder starte den Workflow — deine Idee wird automatisch getestet und gegen alle Baselines gebenchmarkt!

## 🖥️ Lokal ausführen

```bash
pip install -r requirements.txt
pytest -v
python -m benchmarks.runner --bits 32,40,48,56 --samples 3 --timeout 10
```
