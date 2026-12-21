# 🔐 RSAKnacker — Benchmark & Research Report

- **Timestamp (UTC):** 2026-12-21 07:43:22 UTC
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
| #1 | `idea_cpp_pm1` | 🧪 IDEA | **56-bit** | 2 | 0 | **10.04×** |
| #2 | `idea_cpp_uber_hybrid` | 🧪 IDEA | **56-bit** | 2 | 0 | **7.40×** |
| #3 | `cpp_pollard_rho` | 📏 BASE | **56-bit** | 0 | 0 | **6.81×** |
| #4 | `idea_cpp_squfof` | 🧪 IDEA | **56-bit** | 0 | 0 | **5.12×** |
| #5 | `idea_cpp_hart` | 🧪 IDEA | **56-bit** | 0 | 0 | **4.47×** |
| #6 | `idea_cpp_ilp_rho` | 🧪 IDEA | **56-bit** | 0 | 0 | **2.90×** |
| #7 | `idea_cpp_parallel_rho` | 🧪 IDEA | **56-bit** | 0 | 0 | **2.23×** |
| #8 | `idea_cpp_ecm` | 🧪 IDEA | **56-bit** | 0 | 0 | **1.40×** |
| #9 | `idea_hybrid_v1` | 🧪 IDEA | **56-bit** | 0 | 0 | **1.03×** |
| #10 | `williams_p1` | 📏 BASE | **56-bit** | 0 | 0 | **1.03×** |
| #11 | `pollard_rho` | 📏 BASE | **56-bit** | 0 | 0 | **1.00×** |
| #12 | `pollard_p1` | 📏 BASE | **56-bit** | 0 | 0 | **0.94×** |
| #13 | `idea_cpp_siqs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.93×** |
| #14 | `idea_cpp_qs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.46×** |
| #15 | `idea_cpp_mpqs` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.27×** |
| #16 | `idea_fermat_lehman` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.26×** |
| #17 | `fermat` | 📏 BASE | **56-bit** | 0 | 0 | **0.18×** |
| #18 | `quadratic_sieve` | 📏 BASE | **56-bit** | 0 | 0 | **0.18×** |
| #19 | `ecm` | 📏 BASE | **56-bit** | 0 | 0 | **0.14×** |
| #20 | `idea_cpp_trial_division` | 🧪 IDEA | **56-bit** | 0 | 0 | **0.06×** |
| #21 | `trial_division` | 📏 BASE | **56-bit** | 0 | 0 | **0.02×** |

## ⏱️ Runtime Percentiles (median / p50 / p95)

| Algorithm | OK Runs | Median (p50) | p95 |
|---|---|---|---|
| `trial_division` | 20 | 0.03 s | 0.99 s |
| `fermat` | 20 | 0.00 s | 0.05 s |
| `idea_fermat_lehman` | 19 | 0.00 s | 0.05 s |
| `pollard_rho` | 20 | 0.00 s | 0.00 s |
| `pollard_p1` | 20 | 0.00 s | 0.00 s |
| `williams_p1` | 20 | 0.00 s | 0.00 s |
| `ecm` | 20 | 0.00 s | 0.04 s |
| `quadratic_sieve` | 20 | 0.00 s | 0.01 s |
| `cpp_pollard_rho` | 20 | 0.00 s | 0.00 s |
| `idea_hybrid_v1` | 20 | 0.00 s | 0.00 s |
| `idea_cpp_trial_division` | 20 | 0.01 s | 0.30 s |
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
| **48-bit** | ✅ 0.06 s | ✅ 0.01 s | ⚠️ 0.00 s (4 ok, 1 failed/error) | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.01 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.02 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_pm1` (0.00 s) |
| **56-bit** | ✅ 0.97 s | ✅ 0.01 s | ✅ 0.04 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.01 s | ✅ 0.01 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.29 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `idea_cpp_pm1` (0.00 s) |

## 📈 Fastest Runtime Curve (`balanced`)

```mermaid
xychart-beta
    title "Fastest Factorization Time (ms) — balanced"
    x-axis ["32b", "40b", "48b", "56b"]
    y-axis "Time (ms)"
    line [0.01, 0.02, 0.03, 0.04]
```

## 🔮 Scaling & RSA-2048 Extrapolation (`balanced`)

*Log-lineare Modellrechnung für das Testprofil. Daraus lässt sich keine verlässliche Laufzeit für RSA-2048 ableiten.*

| Algorithm | Growth / +8 Bits | Est. RSA-128 | Est. RSA-256 | Est. RSA-512 | Est. RSA-1024 | Est. RSA-2048 |
|---|---|---|---|---|---|---|
| `trial_division` | **15.31×** | 44645635817.62 s | ~10^22.11 yr (🌌) | ~10^60.03 yr (🌌) | ~10^135.86 yr (🌌) | ~10^287.53 yr (🌌) |
| `fermat` | **1.32×** | 1.11 s | 93.46 s | 666485.09 s | ~10^6.03 yr | ~10^21.44 yr (🌌) |
| `idea_fermat_lehman` | **11.02×** | 98829880.80 s | ~10^17.17 yr (🌌) | ~10^50.53 yr (🌌) | ~10^117.24 yr (🌌) | ~10^250.66 yr (🌌) |
| `pollard_rho` | **2.31×** | 2.66 s | 1718926.47 s | ~10^10.36 yr | ~10^33.60 yr (🌌) | ~10^80.08 yr (🌌) |
| `pollard_p1` | **2.40×** | 2.69 s | 3239446.61 s | ~10^11.17 yr | ~10^35.49 yr (🌌) | ~10^84.13 yr (🌌) |
| `williams_p1` | **1.76×** | 0.10 s | 832.61 s | 61943049439.84 s | ~10^19.04 yr (🌌) | ~10^50.52 yr (🌌) |
| `ecm` | **3.03×** | 206.32 s | 10575857918.16 s | ~10^17.94 yr (🌌) | ~10^48.78 yr (🌌) | ~10^110.46 yr (🌌) |
| `quadratic_sieve` | **2.66×** | 43.14 s | 278398430.68 s | ~10^14.57 yr (🌌) | ~10^41.80 yr (🌌) | ~10^96.28 yr (🌌) |
| `cpp_pollard_rho` | **2.09×** | 0.09 s | 10968.19 s | ~10^6.76 yr | ~10^27.19 yr (🌌) | ~10^68.05 yr (🌌) |
| `idea_hybrid_v1` | **3.22×** | 53.44 s | 6984799720.83 s | ~10^18.58 yr (🌌) | ~10^51.04 yr (🌌) | ~10^115.97 yr (🌌) |
| `idea_cpp_trial_division` | **16.05×** | 20385027901.31 s | ~10^22.10 yr (🌌) | ~10^60.67 yr (🌌) | ~10^137.81 yr (🌌) | ~10^292.10 yr (🌌) |
| `idea_cpp_parallel_rho` | **1.80×** | 0.06 s | 714.05 s | 112677776480.77 s | ~10^19.95 yr (🌌) | ~10^52.74 yr (🌌) |
| `idea_cpp_ilp_rho` | **2.01×** | 0.14 s | 10311.15 s | ~10^6.25 yr | ~10^25.72 yr (🌌) | ~10^64.66 yr (🌌) |
| `idea_cpp_squfof` | **1.86×** | 0.03 s | 667.74 s | 264342240081.45 s | ~10^21.12 yr (🌌) | ~10^55.51 yr (🌌) |
| `idea_cpp_hart` | **2.19×** | 0.22 s | 60608.93 s | ~10^8.17 yr | ~10^29.96 yr (🌌) | ~10^73.52 yr (🌌) |
| `idea_cpp_pm1` | **1.35×** | 0.00 s | 0.08 s | 1296.37 s | 344881225025.10 s | ~10^20.89 yr (🌌) |
| `idea_cpp_ecm` | **1.32×** | 0.02 s | 1.85 s | 13218.61 s | 672285591063.21 s | ~10^19.74 yr (🌌) |
| `idea_cpp_qs` | **1.60×** | 0.08 s | 157.61 s | 564869727.04 s | ~10^14.36 yr (🌌) | ~10^40.58 yr (🌌) |
| `idea_cpp_mpqs` | **1.40×** | 0.03 s | 6.83 s | 310397.69 s | ~10^7.31 yr | ~10^25.94 yr (🌌) |
| `idea_cpp_siqs` | **2.05×** | 0.53 s | 51800.32 s | ~10^7.20 yr | ~10^27.17 yr (🌌) | ~10^67.11 yr (🌌) |
| `idea_cpp_uber_hybrid` | **2.03×** | 0.06 s | 4798.82 s | ~10^6.01 yr | ~10^25.66 yr (🌌) | ~10^64.96 yr (🌌) |
