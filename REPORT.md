# 🔐 RSAKnacker — Benchmark & Research Report

- **Timestamp (UTC):** 2026-12-21 08:17:48 UTC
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
| #1 | `idea_cpp_pm1` | 🧪 IDEA | **56-bit** | 2 | 0 | **10.31×** |
| #2 | `idea_cpp_uber_hybrid` | 🧪 IDEA | **56-bit** | 2 | 0 | **7.29×** |
| #3 | `cpp_pollard_rho` | 📏 BASE | **56-bit** | 0 | 0 | **6.35×** |
| #4 | `idea_cpp_squfof` | 🧪 IDEA | **56-bit** | 0 | 0 | **5.87×** |
| #5 | `idea_cpp_hart` | 🧪 IDEA | **56-bit** | 0 | 0 | **4.45×** |
| #6 | `idea_cpp_ilp_rho` | 🧪 IDEA | **56-bit** | 0 | 0 | **2.73×** |
| #7 | `idea_cpp_parallel_rho` | 🧪 IDEA | **56-bit** | 0 | 0 | **2.62×** |
| #8 | `idea_cpp_ecm` | 🧪 IDEA | **56-bit** | 0 | 0 | **1.51×** |
| #9 | `williams_p1` | 📏 BASE | **56-bit** | 0 | 0 | **1.15×** |
| #10 | `pollard_p1` | 📏 BASE | **56-bit** | 0 | 0 | **1.04×** |
| #11 | `pollard_rho` | 📏 BASE | **56-bit** | 0 | 0 | **1.00×** |
| #12 | `idea_cpp_siqs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.94×** |
| #13 | `idea_hybrid_v1` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.94×** |
| #14 | `idea_cpp_qs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.45×** |
| #15 | `idea_fermat_lehman` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.27×** |
| #16 | `fermat` | 📏 BASE | **56-bit** | 0 | 0 | **0.22×** |
| #17 | `idea_cpp_mpqs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.22×** |
| #18 | `quadratic_sieve` | 📏 BASE | **56-bit** | 0 | 0 | **0.20×** |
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
| `idea_cpp_trial_division` | 20 | 0.01 s | 0.28 s |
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
| **32-bit** | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_uber_hybrid` (0.00 s) |
| **40-bit** | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_uber_hybrid` (0.00 s) |
| **48-bit** | ✅ 0.05 s | ✅ 0.01 s | ⚠️ 0.00 s (4 ok, 1 failed/error) | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.01 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.02 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_pm1` (0.00 s) |
| **56-bit** | ✅ 0.91 s | ✅ 0.01 s | ✅ 0.04 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.01 s | ✅ 0.01 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.27 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_pm1` (0.00 s) |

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
| `trial_division` | **16.08×** | 63751692138.02 s | ~10^22.61 yr (🌌) | ~10^61.20 yr (🌌) | ~10^138.40 yr (🌌) | ~10^292.80 yr (🌌) |
| `fermat` | **1.32×** | 0.87 s | 73.87 s | 526807.44 s | ~10^5.93 yr | ~10^21.34 yr (🌌) |
| `idea_fermat_lehman` | **11.11×** | 98176279.02 s | ~10^17.22 yr (🌌) | ~10^50.68 yr (🌌) | ~10^117.60 yr (🌌) | ~10^251.43 yr (🌌) |
| `pollard_rho` | **2.09×** | 1.01 s | 134169.18 s | ~10^7.88 yr | ~10^28.37 yr (🌌) | ~10^69.37 yr (🌌) |
| `pollard_p1` | **2.60×** | 5.56 s | 24557767.21 s | ~10^13.18 yr (🌌) | ~10^39.76 yr (🌌) | ~10^92.92 yr (🌌) |
| `williams_p1` | **1.73×** | 0.07 s | 455.71 s | 19444521355.27 s | ~10^18.05 yr (🌌) | ~10^48.57 yr (🌌) |
| `ecm` | **3.03×** | 184.22 s | 9425234560.47 s | ~10^17.89 yr (🌌) | ~10^48.73 yr (🌌) | ~10^110.40 yr (🌌) |
| `quadratic_sieve` | **2.69×** | 41.93 s | 309908918.17 s | ~10^14.73 yr (🌌) | ~10^42.20 yr (🌌) | ~10^97.15 yr (🌌) |
| `cpp_pollard_rho` | **1.95×** | 0.05 s | 2048.03 s | ~10^5.13 yr | ~10^23.75 yr (🌌) | ~10^61.01 yr (🌌) |
| `idea_hybrid_v1` | **3.16×** | 47.08 s | 4650704966.11 s | ~10^18.16 yr (🌌) | ~10^50.14 yr (🌌) | ~10^114.09 yr (🌌) |
| `idea_cpp_trial_division` | **17.67×** | 46278493068.03 s | ~10^23.12 yr (🌌) | ~10^63.03 yr (🌌) | ~10^142.85 yr (🌌) | ~10^302.49 yr (🌌) |
| `idea_cpp_parallel_rho` | **2.06×** | 0.19 s | 19027.68 s | ~10^6.80 yr | ~10^26.83 yr (🌌) | ~10^66.91 yr (🌌) |
| `idea_cpp_ilp_rho` | **1.97×** | 0.12 s | 6152.21 s | ~10^5.74 yr | ~10^24.63 yr (🌌) | ~10^62.42 yr (🌌) |
| `idea_cpp_squfof` | **1.82×** | 0.02 s | 325.91 s | 66347707239.02 s | ~10^19.94 yr (🌌) | ~10^53.18 yr (🌌) |
| `idea_cpp_hart` | **2.06×** | 0.11 s | 12018.91 s | ~10^6.64 yr | ~10^26.75 yr (🌌) | ~10^66.97 yr (🌌) |
| `idea_cpp_pm1` | **1.32×** | 0.00 s | 0.05 s | 335.77 s | 17076716854.98 s | ~10^18.15 yr (🌌) |
| `idea_cpp_ecm` | **1.32×** | 0.01 s | 1.03 s | 7373.61 s | 375014366329.33 s | ~10^19.49 yr (🌌) |
| `idea_cpp_qs` | **1.45×** | 0.03 s | 11.64 s | 1666316.70 s | ~10^9.03 yr | ~10^29.66 yr (🌌) |
| `idea_cpp_mpqs` | **1.32×** | 0.04 s | 3.05 s | 21784.50 s | ~10^4.55 yr | ~10^19.96 yr (🌌) |
| `idea_cpp_siqs` | **1.94×** | 0.28 s | 10783.46 s | ~10^5.72 yr | ~10^24.09 yr (🌌) | ~10^60.83 yr (🌌) |
| `idea_cpp_uber_hybrid` | **1.94×** | 0.04 s | 1387.58 s | ~10^4.83 yr | ~10^23.19 yr (🌌) | ~10^59.92 yr (🌌) |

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

