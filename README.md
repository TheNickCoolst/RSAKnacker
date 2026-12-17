# 🔐 RSAKnacker — High-Performance RSA Factorization & Research Lab

Ein modulares **Python + C++20 (64/128/256-Bit CIOS Montgomery)** Benchmark- und Experimentier-Labor, um mit **GitHub Actions** reproduzierbar zu messen, wie lange aktuelle RSA-Faktorisierungsalgorithmen brauchen — und um **eigene neue Ideen** direkt im Leaderboard dagegen antreten zu lassen.

## ⚡ 19 Algorithmen (Baselines + Native C++20 Ideen bis 250 Bit)

| Algorithmus | Typ | Sprache | Highlight |
|---|---|---|---|
| `trial_division` | 📏 Baseline | Python | `6k ± 1`-Referenz |
| `fermat` | 📏 Baseline | Python | Nahe Primzahlen (`close_primes`) |
| `pollard_rho` | 📏 Baseline | Python | Brent-Rho + Batch-GCD |
| `pollard_p1` | 📏 Baseline | Python | Glattes `p - 1` |
| `williams_p1` | 📏 Baseline | Python | Lucas-Folgen für glattes `p + 1` |
| `ecm` | 📏 Baseline | Python | Lenstra Elliptic Curve Method |
| `quadratic_sieve` | 📏 Baseline | Python | Subexponentielles Sieb (GF(2) Bitmasks) |
| `cpp_pollard_rho` | 📏 Baseline | **C++20** | 64/128/256-Bit CIOS Montgomery Brent-Rho (`ctypes`) |
| `idea_hybrid_v1` | 🧪 Idea | Python | Adaptives Portfolio (Wheel → Fermat → p-1 → 256-Batch Rho) |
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
2. Wähle ein Preset (`quick`, `standard`, `extreme`, `demo-2048`) oder eigene `bits` (z. B. `48,64,72,80,88,96,128,144`), Profil (`balanced`, `close_primes`, `smooth`, `all`) und Timeout.
3. Auswertung (🏆 Leaderboard, 📊 Tabellen, 📈 Mermaid-Chart & 🔮 RSA-2048-Extrapolation) erscheint direkt in der **GitHub Actions Job Summary**.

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
den schnelleren JSON-Encoder `orjson`. Ohne ihn nutzt die Demo die Standardbibliothek.

```bash
python3 -m benchmarks.runner --demo-2048 --repeat 10 --interactive
```

Die erste Serie startet sofort. Mit **Enter** berechnest und prüfst du alle
30 Ergebnisse erneut. Mit **q** und **Enter** beendest du die Sitzung.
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
direkt im Hauptprozess. Andernfalls startet der Runner wie bisher für jedes
Beispiel einen eigenen Prozess. Das Zeitlimit gilt in beiden Fällen pro Beispiel.
Der Runner prüft das Ergebnis und protokolliert Vorbereitung und Faktorisierung
getrennt in `results/latest.json` und `results/summary.md`. Die Messwerte gelten
nur für diese künstlichen Beispiele und lassen sich nicht auf reguläre
RSA-2048-Schlüssel übertragen.
