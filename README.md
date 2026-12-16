# 🔐 RSAKnacker — High-Performance RSA Factorization & Research Lab

Ein modulares **Python + C++20** Benchmark- und Experimentier-Labor, um mit **GitHub Actions** reproduzierbar zu messen, wie lange aktuelle RSA-Faktorisierungsalgorithmen brauchen — und um **eigene neue Ideen** direkt im Leaderboard dagegen antreten zu lassen.

## ⚡ Was drin steckt

### 10 Algorithmen (Baselines + erste eigene Ideen)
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
3. Optional: Profil (`balanced`, `close_primes`, `smooth`, `all`), einzelne Algorithmen oder Timeout anpassen.

## 💡 Eigene Idee bauen & testen

1. Kopiere `algorithms/custom_idea_template.py` (oder erweitere `native/fast_factor.cpp` für C++-Speed).
2. Setze `category = "idea"` und implementiere `factor(self, n: int)`.
3. Registriere die Klasse in `algorithms/__init__.py`.
4. Push auf `main` → automatische Korrektheitsprüfung (`pytest`) + Leaderboard-Vergleich in GitHub Actions!
