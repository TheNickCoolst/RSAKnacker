# 🔐 RSAKnacker — High-Performance RSA Factorization & Research Lab

Ein modulares **Python + C++20** Benchmark- und Experimentier-Labor, um mit **GitHub Actions** reproduzierbar zu messen, wie lange aktuelle RSA-Faktorisierungsalgorithmen brauchen — und um **eigene neue Ideen** direkt im Leaderboard dagegen antreten zu lassen.

## ⚡ Was drin steckt

### Auswahl der Algorithmen
| Algorithmus | Typ | Sprache | Stärke |
|---|---|---|---|
| `trial_division` | 📏 Baseline | Python | Referenz für kleine Bitlängen (`6k ± 1`) |
| `fermat` | 📏 Baseline | Python | Extrem schnell bei nahen Primzahlen (`close_primes`) |
| `pollard_rho` | 📏 Baseline | Python | Klassischer Brent-Rho + Batch-GCD |
| `pollard_p1` | 📏 Baseline | Python | Knackt Schlüssel mit glattem `p - 1` |
| `williams_p1` | 📏 Baseline | Python | Lucas-Folgen für glattes `p + 1` |
| `ecm` | 📏 Baseline | Python | Lenstra Elliptic Curve Method (Montgomery-Koordinaten) |
| `quadratic_sieve` | 📏 Baseline | Python | Subexponentielles Sieb (Tonelli-Shanks + GF(2)-Bitmasks) |
| `cpp_pollard_rho` | 📏 Baseline | **C++20** | 128-Bit Native Turbo-Baseline (`-O3 -march=native`) |
| `idea_hybrid_v1` | 🧪 Idea | Python | Adaptives Portfolio (Wheel → Fermat → p-1 → 256-Batch Rho) |
| `idea_cpp_parallel_rho` | 🧪 Idea | **C++20** | Multi-Core Race über alle CPU-Kerne + Instant-Fermat-Probe |
| `idea_cpp_uber_hybrid` | 🧪 Idea | **C++20** | Prüft zuerst Fermat und Pollard p−1, nutzt danach je nach Größe Brent-Rho, SQUFOF oder MPQS |

### 📊 Automatische GitHub Actions Auswertung
Jeder Lauf schreibt direkt in die **GitHub Actions Job Summary**:
- 🏆 **Algorithm Leaderboard** (Rank, Max Bits Cracked, Wins, Speedup vs. `pollard_rho`)
- 📊 **Vergleichstabellen** pro Schlüssel-Profil (`balanced`, `close_primes`, `smooth`)
- 📈 **Mermaid Runtime-Chart** (direkt gerendert in GitHub!)
- 🔮 **RSA-2048 Extrapolation** (Log-lineare Hochrechnung auf RSA-128 bis RSA-2048)

## 🚀 Benchmark auf GitHub Actions starten

1. Öffne **Actions** → **RSA Factorization Benchmark** → **Run workflow**.
2. Wähle ein Preset:
   - `quick`: `32,40,48,56` Bit (Sekunden-Check)
   - `standard`: `32,40,48,56,64,72` Bit (Standard-Vergleich)
   - `extreme`: `48,56,64,72,80,88,96` Bit (Härtetest für C++ Multi-Core, QS & ECM)
   - `demo-2048` nutzt 2048-Bit-Laborbeispiele und legt `close_primes` und `fermat` fest.
3. Optional: Profil (`balanced`, `close_primes`, `smooth`, `all`), einzelne Algorithmen oder Timeout anpassen.

### 2048-Bit-Labortest lokal ausführen

```bash
python3 -m benchmarks.runner --demo-2048 --samples 3 --repeat 10
```

Mit `--repeat 10` startet Python einmal und prüft dieselben drei Testzahlen
zehnmal. Jede der 30 Messungen steht mit `run_index` und `sample_index` in
`results/latest.json`. Ohne `--repeat` läuft die Demo lokal einmal. In GitHub
Actions sind für `demo-2048` zehn Durchläufe voreingestellt.

Für mehrere Testserien hintereinander bleibt Python mit dieser Option geöffnet.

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

Die native C++-Engine unterstützt Eingaben bis 123 Bit. Ihr neuer p−1-Schnelltest
hilft vor allem beim Profil `smooth`. Die Beschleunigung hängt vom Profil und
der Bitlänge ab.

## 💡 Eigene Idee bauen & testen

1. Kopiere `algorithms/custom_idea_template.py` (oder erweitere `native/fast_factor.cpp` für C++-Speed).
2. Setze `category = "idea"` und implementiere `factor(self, n: int)`.
3. Registriere die Klasse in `algorithms/__init__.py`.
4. Push auf `main` → automatische Korrektheitsprüfung (`pytest`) + Leaderboard-Vergleich in GitHub Actions!
