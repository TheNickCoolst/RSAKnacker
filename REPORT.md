# 🔐 RSAKnacker — Benchmark & Research Report

- **Timestamp (UTC):** 2026-12-21 08:13:01 UTC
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
| #1 | `idea_cpp_pm1` | 🧪 IDEA | **56-bit** | 2 | 0 | **10.50×** |
| #2 | `idea_cpp_squfof` | 🧪 IDEA | **56-bit** | 1 | 0 | **6.15×** |
| #3 | `idea_cpp_hart` | 🧪 IDEA | **56-bit** | 1 | 0 | **4.57×** |
| #4 | `idea_cpp_uber_hybrid` | 🧪 IDEA | **56-bit** | 0 | 0 | **6.65×** |
| #5 | `cpp_pollard_rho` | 📏 BASE | **56-bit** | 0 | 0 | **5.74×** |
| #6 | `idea_cpp_ilp_rho` | 🧪 IDEA | **56-bit** | 0 | 0 | **3.20×** |
| #7 | `idea_cpp_parallel_rho` | 🧪 IDEA | **56-bit** | 0 | 0 | **2.66×** |
| #8 | `idea_cpp_ecm` | 🧪 IDEA | **56-bit** | 0 | 0 | **1.57×** |
| #9 | `williams_p1` | 📏 BASE | **56-bit** | 0 | 0 | **1.06×** |
| #10 | `idea_hybrid_v1` | 🧪 IDEA | **56-bit** | 0 | 0 | **1.04×** |
| #11 | `pollard_rho` | 📏 BASE | **56-bit** | 0 | 0 | **1.00×** |
| #12 | `pollard_p1` | 📏 BASE | **56-bit** | 0 | 0 | **0.92×** |
| #13 | `idea_cpp_siqs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.83×** |
| #14 | `idea_cpp_qs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.47×** |
| #15 | `idea_fermat_lehman` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.24×** |
| #16 | `idea_cpp_mpqs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.23×** |
| #17 | `fermat` | 📏 BASE | **56-bit** | 0 | 0 | **0.22×** |
| #18 | `quadratic_sieve` | 📏 BASE | **56-bit** | 0 | 0 | **0.19×** |
| #19 | `ecm` | 📏 BASE | **56-bit** | 0 | 0 | **0.15×** |
| #20 | `idea_cpp_trial_division` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.06×** |
| #21 | `trial_division` | 📏 BASE | **56-bit** | 0 | 0 | **0.02×** |

## ⏱️ Runtime Percentiles (median / p50 / p95)

| Algorithm | OK Runs | Median (p50) | p95 |
|---|---|---|---|
| `trial_division` | 20 | 0.02 s | 0.92 s |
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
| **32-bit** | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_hart` (0.00 s) |
| **40-bit** | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_squfof` (0.00 s) |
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
| `trial_division` | **15.97×** | 59358077384.29 s | ~10^22.53 yr (🌌) | ~10^61.03 yr (🌌) | ~10^138.04 yr (🌌) | ~10^292.05 yr (🌌) |
| `fermat` | **1.32×** | 1.25 s | 105.70 s | 753777.29 s | ~10^6.08 yr | ~10^21.50 yr (🌌) |
| `idea_fermat_lehman` | **10.64×** | 63975179.67 s | ~10^16.74 yr (🌌) | ~10^49.59 yr (🌌) | ~10^115.31 yr (🌌) | ~10^246.74 yr (🌌) |
| `pollard_rho` | **1.80×** | 0.29 s | 3626.50 s | 575550577788.00 s | ~10^20.66 yr (🌌) | ~10^53.46 yr (🌌) |
| `pollard_p1` | **2.70×** | 9.27 s | 74775992.52 s | ~10^14.19 yr (🌌) | ~10^41.81 yr (🌌) | ~10^97.07 yr (🌌) |
| `williams_p1` | **1.76×** | 0.09 s | 800.61 s | 61310371573.90 s | ~10^19.06 yr (🌌) | ~10^50.59 yr (🌌) |
| `ecm` | **3.12×** | 237.46 s | 18741872152.15 s | ~10^18.57 yr (🌌) | ~10^50.16 yr (🌌) | ~10^113.33 yr (🌌) |
| `quadratic_sieve` | **2.62×** | 33.31 s | 164858052.17 s | ~10^14.11 yr (🌌) | ~10^40.89 yr (🌌) | ~10^94.44 yr (🌌) |
| `cpp_pollard_rho` | **2.09×** | 0.10 s | 13312.84 s | ~10^6.87 yr | ~10^27.35 yr (🌌) | ~10^68.32 yr (🌌) |
| `idea_hybrid_v1` | **3.26×** | 58.70 s | 9398129216.47 s | ~10^18.88 yr (🌌) | ~10^51.70 yr (🌌) | ~10^117.34 yr (🌌) |
| `idea_cpp_trial_division` | **15.87×** | 16441956766.35 s | ~10^21.93 yr (🌌) | ~10^60.34 yr (🌌) | ~10^137.18 yr (🌌) | ~10^290.85 yr (🌌) |
| `idea_cpp_parallel_rho` | **2.12×** | 0.25 s | 41724.11 s | ~10^7.56 yr | ~10^28.44 yr (🌌) | ~10^70.19 yr (🌌) |
| `idea_cpp_ilp_rho` | **2.03×** | 0.14 s | 11517.75 s | ~10^6.42 yr | ~10^26.14 yr (🌌) | ~10^65.59 yr (🌌) |
| `idea_cpp_squfof` | **2.07×** | 0.08 s | 9558.27 s | ~10^6.59 yr | ~10^26.80 yr (🌌) | ~10^67.22 yr (🌌) |
| `idea_cpp_hart` | **2.17×** | 0.19 s | 45493.34 s | ~10^7.93 yr | ~10^29.46 yr (🌌) | ~10^72.53 yr (🌌) |
| `idea_cpp_pm1` | **1.32×** | 0.00 s | 0.04 s | 294.09 s | 14956873106.14 s | ~10^18.09 yr (🌌) |
| `idea_cpp_ecm` | **1.32×** | 0.01 s | 0.83 s | 5921.72 s | 301172687869.56 s | ~10^19.39 yr (🌌) |
| `idea_cpp_qs` | **1.53×** | 0.05 s | 43.01 s | 31637395.24 s | ~10^11.73 yr | ~10^35.20 yr (🌌) |
| `idea_cpp_mpqs` | **1.32×** | 0.04 s | 3.01 s | 21501.06 s | 1093522347736.70 s | ~10^19.95 yr (🌌) |
| `idea_cpp_siqs` | **1.79×** | 0.14 s | 1556.01 s | 196376618670.83 s | ~10^20.00 yr (🌌) | ~10^52.40 yr (🌌) |
| `idea_cpp_uber_hybrid` | **1.89×** | 0.03 s | 788.54 s | 542170520354.35 s | ~10^21.91 yr (🌌) | ~10^57.26 yr (🌌) |

## 🎲 Seed-Variation (quick, 5 Samples/Bit, 30 s Timeout)

Die folgenden Läufe nutzen denselben Code und dieselben Parameter, aber unterschiedliche feste Seeds. Die Streuung der Fehlschläge kommt von algorithmischen Grenzen (z. B. nicht-glatte Faktoren), nicht von einem Bug.

| Seed | OK | Timeout | Failed | Error |
|---:|---:|---:|---:|---:|
| 42 | 419 | 0 | 1 | 0 |
| 1 | 413 | 0 | 7 | 0 |
| 2 | 409 | 0 | 11 | 0 |
| 3 | 414 | 0 | 6 | 0 |
| 7 | 414 | 0 | 6 | 0 |
