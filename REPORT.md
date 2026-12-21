# 🔐 RSAKnacker — Benchmark & Research Report

- **Timestamp (UTC):** 2026-12-21 08:22:25 UTC
- **Hardware:** Python 3.13.13 | `arm` | **15 CPU Cores**
- **Config:** Preset=`quick` | Bits=`32,40,48,56` | Samples/Bit=`5` | Timeout=`30.0s`
- **Runner:** 1.2.0 | **Status:** 419 ok, 0 timeout, 1 failed, 0 error

Legende: ✅ alle Beispiele ok · ⚠️ nur ein Teil der Beispiele ok · ⏱️ Timeout · ❌ failed oder error

## ❌ Fehlgeschlagene Fälle

| Algorithm | Profil | Bits | Sample | N | Status | Error |
|---|---|---|---|---|---|---|
| `idea_fermat_lehman` | `balanced` | 48-bit | #5 | `146172249102307` | `failed` | Invalid result: None |

## 🏆 Algorithm Leaderboard

| Rank | Algorithm | Type | Max Bits Factored (test data) | Wins | Timeouts | Avg Speedup vs `pollard_rho` |
|---|---|---|---|---|---|---|
| #1 | `idea_cpp_pm1` | 🧪 IDEA | **56-bit** | 2 | 0 | **10.38×** |
| #2 | `idea_cpp_squfof` | 🧪 IDEA | **56-bit** | 1 | 0 | **6.51×** |
| #3 | `idea_cpp_ilp_rho` | 🧪 IDEA | **56-bit** | 1 | 0 | **3.00×** |
| #4 | `idea_cpp_uber_hybrid` | 🧪 IDEA | **56-bit** | 0 | 0 | **6.95×** |
| #5 | `cpp_pollard_rho` | 📏 BASE | **56-bit** | 0 | 0 | **6.30×** |
| #6 | `idea_cpp_hart` | 🧪 IDEA | **56-bit** | 0 | 0 | **4.78×** |
| #7 | `idea_cpp_parallel_rho` | 🧪 IDEA | **56-bit** | 0 | 0 | **2.73×** |
| #8 | `idea_cpp_ecm` | 🧪 IDEA | **56-bit** | 0 | 0 | **1.63×** |
| #9 | `williams_p1` | 📏 BASE | **56-bit** | 0 | 0 | **1.05×** |
| #10 | `pollard_rho` | 📏 BASE | **56-bit** | 0 | 0 | **1.00×** |
| #11 | `idea_hybrid_v1` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.97×** |
| #12 | `pollard_p1` | 📏 BASE | **56-bit** | 0 | 0 | **0.96×** |
| #13 | `idea_cpp_siqs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.94×** |
| #14 | `idea_cpp_qs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.44×** |
| #15 | `idea_fermat_lehman` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.28×** |
| #16 | `idea_cpp_mpqs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.28×** |
| #17 | `fermat` | 📏 BASE | **56-bit** | 0 | 0 | **0.22×** |
| #18 | `quadratic_sieve` | 📏 BASE | **56-bit** | 0 | 0 | **0.19×** |
| #19 | `ecm` | 📏 BASE | **56-bit** | 0 | 0 | **0.15×** |
| #20 | `idea_cpp_trial_division` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.06×** |
| #21 | `trial_division` | 📏 BASE | **56-bit** | 0 | 0 | **0.02×** |

## ⏱️ Runtime Percentiles (median / p50 / p95)

| Algorithm | OK Runs | Median (p50) | p95 |
|---|---|---|---|
| `trial_division` | 20 | 0.02 s | 0.93 s |
| `fermat` | 20 | 0.00 s | 0.04 s |
| `idea_fermat_lehman` | 19 | 0.00 s | 0.04 s |
| `pollard_rho` | 20 | 0.00 s | 0.00 s |
| `pollard_p1` | 20 | 0.00 s | 0.00 s |
| `williams_p1` | 20 | 0.00 s | 0.00 s |
| `ecm` | 20 | 0.00 s | 0.03 s |
| `quadratic_sieve` | 20 | 0.00 s | 0.01 s |
| `cpp_pollard_rho` | 20 | 0.00 s | 0.00 s |
| `idea_hybrid_v1` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_trial_division` | 20 | 0.01 s | 0.27 s |
| `idea_cpp_parallel_rho` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_ilp_rho` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_squfof` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_hart` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_pm1` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_ecm` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_qs` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_mpqs` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_siqs` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_uber_hybrid` | 20 | 0.00 s | 0.00 s |

## 📊 Profil: `balanced`

| Bits | `trial_division` | `fermat` | `idea_fermat_lehman` | `pollard_rho` | `pollard_p1` | `williams_p1` | `ecm` | `quadratic_sieve` | `cpp_pollard_rho` | `idea_hybrid_v1` | `idea_cpp_trial_division` | `idea_cpp_parallel_rho` | `idea_cpp_ilp_rho` | `idea_cpp_squfof` | `idea_cpp_hart` | `idea_cpp_pm1` | `idea_cpp_ecm` | `idea_cpp_qs` | `idea_cpp_mpqs` | `idea_cpp_siqs` | `idea_cpp_uber_hybrid` | 🏆 Fastest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **32-bit** | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_ilp_rho` (0.00 s) |
| **40-bit** | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_squfof` (0.00 s) |
| **48-bit** | ✅ 0.05 s | ✅ 0.01 s | ⚠️ 0.00 s (4 ok, 1 failed/error) | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.01 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.01 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_pm1` (0.00 s) |
| **56-bit** | ✅ 0.90 s | ✅ 0.01 s | ✅ 0.03 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.01 s | ✅ 0.01 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.26 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_pm1` (0.00 s) |

## 📈 Fastest Runtime Curve (`balanced`)

```mermaid
xychart-beta
    title "Fastest Factorization Time (ms) — balanced"
    x-axis ["32b", "40b", "48b", "56b"]
    y-axis "Time (ms)"
    line [0.01, 0.02, 0.02, 0.04]
```

## 🔮 Scaling & RSA-2048 Extrapolation (`balanced`)

*Log-lineare Modellrechnung für das Testprofil. Daraus lässt sich keine verlässliche Laufzeit für RSA-2048 ableiten.*

| Algorithm | Growth / +8 Bits | Est. RSA-128 | Est. RSA-256 | Est. RSA-512 | Est. RSA-1024 | Est. RSA-2048 |
|---|---|---|---|---|---|---|
| `trial_division` | **15.92×** | 58123730631.89 s | ~10^22.50 yr (🌌) | ~10^60.96 yr (🌌) | ~10^137.88 yr (🌌) | ~10^291.74 yr (🌌) |
| `fermat` | **1.32×** | 1.85 s | 156.34 s | 1114962.52 s | ~10^6.25 yr | ~10^21.67 yr (🌌) |
| `idea_fermat_lehman` | **10.97×** | 83052649.28 s | ~10^17.07 yr (🌌) | ~10^50.36 yr (🌌) | ~10^116.94 yr (🌌) | ~10^250.10 yr (🌌) |
| `pollard_rho` | **2.20×** | 1.56 s | 467291.04 s | ~10^9.12 yr | ~10^31.03 yr (🌌) | ~10^74.85 yr (🌌) |
| `pollard_p1` | **2.57×** | 5.25 s | 18906621.02 s | ~10^12.89 yr (🌌) | ~10^39.12 yr (🌌) | ~10^91.57 yr (🌌) |
| `williams_p1` | **1.77×** | 0.09 s | 860.05 s | 70875443242.44 s | ~10^19.18 yr (🌌) | ~10^50.85 yr (🌌) |
| `ecm` | **3.02×** | 175.55 s | 8601236003.57 s | ~10^17.82 yr (🌌) | ~10^48.58 yr (🌌) | ~10^110.10 yr (🌌) |
| `quadratic_sieve` | **2.64×** | 36.16 s | 203912388.15 s | ~10^14.31 yr (🌌) | ~10^41.32 yr (🌌) | ~10^95.33 yr (🌌) |
| `cpp_pollard_rho` | **1.97×** | 0.05 s | 2504.79 s | ~10^5.32 yr | ~10^24.15 yr (🌌) | ~10^61.81 yr (🌌) |
| `idea_hybrid_v1` | **3.17×** | 47.93 s | 5068350141.25 s | ~10^18.25 yr (🌌) | ~10^50.35 yr (🌌) | ~10^114.55 yr (🌌) |
| `idea_cpp_trial_division` | **16.77×** | 27295925119.62 s | ~10^22.53 yr (🌌) | ~10^61.72 yr (🌌) | ~10^140.09 yr (🌌) | ~10^296.84 yr (🌌) |
| `idea_cpp_parallel_rho` | **2.16×** | 0.31 s | 70820.64 s | ~10^8.08 yr | ~10^29.54 yr (🌌) | ~10^72.47 yr (🌌) |
| `idea_cpp_ilp_rho` | **2.15×** | 0.26 s | 54513.22 s | ~10^7.88 yr | ~10^29.16 yr (🌌) | ~10^71.73 yr (🌌) |
| `idea_cpp_squfof` | **2.16×** | 0.12 s | 27692.96 s | ~10^7.64 yr | ~10^29.02 yr (🌌) | ~10^71.80 yr (🌌) |
| `idea_cpp_hart` | **2.25×** | 0.26 s | 107437.59 s | ~10^8.77 yr | ~10^31.26 yr (🌌) | ~10^76.23 yr (🌌) |
| `idea_cpp_pm1` | **1.32×** | 0.00 s | 0.04 s | 270.66 s | 13765556348.53 s | ~10^18.05 yr (🌌) |
| `idea_cpp_ecm` | **1.32×** | 0.01 s | 0.81 s | 5785.92 s | 294266290908.72 s | ~10^19.38 yr (🌌) |
| `idea_cpp_qs` | **1.51×** | 0.05 s | 37.29 s | 21343976.27 s | ~10^11.35 yr | ~10^34.38 yr (🌌) |
| `idea_cpp_mpqs` | **1.55×** | 0.09 s | 101.50 s | 128404560.76 s | ~10^12.81 yr (🌌) | ~10^37.22 yr (🌌) |
| `idea_cpp_siqs` | **2.00×** | 0.38 s | 24712.36 s | ~10^6.51 yr | ~10^25.75 yr (🌌) | ~10^64.23 yr (🌌) |
| `idea_cpp_uber_hybrid` | **1.96×** | 0.04 s | 1969.88 s | ~10^5.14 yr | ~10^23.82 yr (🌌) | ~10^61.19 yr (🌌) |

## 🎲 Seed-Variation (quick, 5 Samples/Bit, 30 s Timeout)

Die folgenden Läufe nutzen denselben Code und dieselben Parameter, aber unterschiedliche feste Seeds. Die Streuung der Fehlschläge kommt von algorithmischen Grenzen (z. B. nicht-glatte Faktoren), nicht von einem Bug.

| Seed | OK | Timeout | Failed | Error |
|---:|---:|---:|---:|---:|
| 42 | 419 | 0 | 1 | 0 |
| 1 | 413 | 0 | 7 | 0 |
| 2 | 409 | 0 | 11 | 0 |
| 3 | 414 | 0 | 6 | 0 |
| 7 | 414 | 0 | 6 | 0 |
## Wiederkehrende Fehlschläge

- `pollard_p1` und `idea_cpp_pm1`: schlagen fehl, wenn p-1 einen großen Primfaktor hat (nicht B-glatt).
- `idea_fermat_lehman`: schlägt fehl, wenn die Lehman-Multiplikatoren für das gegebene n nicht ausreichen.
- Gemessene Option: Bound auf 1.000.000/2.000.000 an n=2282926673 erhöht; weiterhin None. Daher kein Default-Change.

