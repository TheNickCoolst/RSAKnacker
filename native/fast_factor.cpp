#include <algorithm>
#include <atomic>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
#include <mutex>
#include <string>
#include <thread>
#include <unordered_map>
#include <utility>
#include <vector>

#ifdef __AVX2__
#include <immintrin.h>
#endif

using u32 = uint32_t;
using u64 = uint64_t;
using i64 = int64_t;
using u128 = unsigned __int128;
using i128 = __int128;

static u128 parse_u128(const char *s) {
    u128 val = 0;
    for (; *s; ++s) {
        if (*s >= '0' && *s <= '9') val = val * 10 + static_cast<u128>(*s - '0');
    }
    return val;
}

static std::string to_string_u128(u128 v) {
    if (v == 0) return "0";
    std::string out;
    while (v > 0) {
        out.push_back(static_cast<char>('0' + static_cast<int>(v % 10)));
        v /= 10;
    }
    std::reverse(out.begin(), out.end());
    return out;
}

static inline int ctz_u128(u128 x) {
    u64 lo = static_cast<u64>(x);
    if (lo != 0) return std::countr_zero(lo);
    return 64 + std::countr_zero(static_cast<u64>(x >> 64));
}

static inline int bit_length_u128(u128 x) {
    if (x == 0) return 0;
    u64 hi = static_cast<u64>(x >> 64);
    if (hi != 0) return 128 - std::countl_zero(hi);
    return 64 - std::countl_zero(static_cast<u64>(x));
}

static inline u64 gcd_u64(u64 a, u64 b) {
    if (a == 0) return b;
    if (b == 0) return a;
    int shift = std::countr_zero(a | b);
    a >>= std::countr_zero(a);
    do {
        b >>= std::countr_zero(b);
        if (a > b) std::swap(a, b);
        b -= a;
    } while (b != 0);
    return a << shift;
}

static inline u128 gcd_u128(u128 a, u128 b) {
    if (a == 0) return b;
    if (b == 0) return a;
    int shift = ctz_u128(a | b);
    a >>= ctz_u128(a);
    do {
        b >>= ctz_u128(b);
        if (a > b) std::swap(a, b);
        b -= a;
    } while (b != 0);
    return a << shift;
}

static inline u64 abs_diff_u64(u64 a, u64 b) { return a >= b ? (a - b) : (b - a); }
static inline u128 abs_diff_u128(u128 a, u128 b) { return a >= b ? (a - b) : (b - a); }

static inline std::pair<u128, u128> mul128(u128 a, u128 b) {
    u64 a_lo = static_cast<u64>(a), a_hi = static_cast<u64>(a >> 64);
    u64 b_lo = static_cast<u64>(b), b_hi = static_cast<u64>(b >> 64);

    u128 p0 = static_cast<u128>(a_lo) * b_lo;
    u128 p1 = static_cast<u128>(a_lo) * b_hi;
    u128 p2 = static_cast<u128>(a_hi) * b_lo;
    u128 p3 = static_cast<u128>(a_hi) * b_hi;

    u128 mid = (p0 >> 64) + static_cast<u64>(p1) + static_cast<u64>(p2);
    u128 lo = (p0 & 0xFFFFFFFFFFFFFFFFULL) | (mid << 64);
    u128 hi = p3 + (p1 >> 64) + (p2 >> 64) + (mid >> 64);
    return {hi, lo};
}

static inline u64 powmod_u64(u64 base, u64 exp, u64 mod) {
    u64 res = 1;
    base %= mod;
    while (exp > 0) {
        if (exp & 1) res = static_cast<u64>((static_cast<u128>(res) * base) % mod);
        base = static_cast<u64>((static_cast<u128>(base) * base) % mod);
        exp >>= 1;
    }
    return res;
}

static inline bool is_prime_u64(u64 n) {
    if (n < 2) return false;
    static constexpr u64 small[] = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37};
    for (u64 p : small) {
        if (n == p) return true;
        if (n % p == 0) return false;
    }
    u64 d = n - 1;
    int s = std::countr_zero(d);
    d >>= s;
    for (u64 a : {2ULL, 3ULL, 5ULL, 7ULL, 11ULL, 13ULL, 17ULL}) {
        if (a >= n) continue;
        u64 x = powmod_u64(a, d, n);
        if (x == 1 || x == n - 1) continue;
        bool composite = true;
        for (int r = 1; r < s; ++r) {
            x = static_cast<u64>((static_cast<u128>(x) * x) % n);
            if (x == n - 1) { composite = false; break; }
        }
        if (composite) return false;
    }
    return true;
}

static inline u64 isqrt_u64(u64 n) {
    if (n == 0) return 0;
    u64 x = static_cast<u64>(std::sqrt(static_cast<double>(n)));
    while ((static_cast<u128>(x) + 1) * (static_cast<u128>(x) + 1) <= n) ++x;
    while (static_cast<u128>(x) * x > n) --x;
    return x;
}

static u128 isqrt_u128(u128 n) {
    if (n == 0) return 0;
    u128 x = static_cast<u128>(1) << ((bit_length_u128(n) + 1) / 2);
    while (true) {
        u128 y = (x + n / x) >> 1;
        if (y >= x) return x;
        x = y;
    }
}

static constexpr u64 QR_MASK_64 = 0x0202021202030213ULL;
static constexpr u64 QR_MASK_63 = 0x0402483012450293ULL;

static inline bool maybe_square_u64(u64 x) {
    if (!((QR_MASK_64 >> (x & 63)) & 1ULL)) return false;
    if (!((QR_MASK_63 >> (x % 63)) & 1ULL)) return false;
    return true;
}

static inline bool maybe_square_u128(u128 x) {
    if (!((QR_MASK_64 >> (static_cast<u64>(x) & 63)) & 1ULL)) return false;
    if (!((QR_MASK_63 >> static_cast<u64>(x % 63)) & 1ULL)) return false;
    return true;
}

// ============================================================================
// 64-bit & 128-bit Montgomery Arithmetic
// ============================================================================
struct Mont64 {
    u64 n, n_inv, r2, one;

    explicit Mont64(u64 mod) : n(mod) {
        u64 inv = mod;
        for (int i = 0; i < 5; ++i) inv *= 2ULL - mod * inv;
        n_inv = ~inv + 1ULL;
        u64 r_mod = static_cast<u64>((static_cast<u128>(1) << 64) % mod);
        r2 = static_cast<u64>((static_cast<u128>(r_mod) * r_mod) % mod);
        one = r_mod;
    }

    inline u64 redc(u128 t) const {
        u64 m = static_cast<u64>(t) * n_inv;
        u64 u = static_cast<u64>((t + static_cast<u128>(m) * n) >> 64);
        return u >= n ? u - n : u;
    }

    inline u64 add(u64 a, u64 b) const { u64 s = a + b; return s >= n ? s - n : s; }
    inline u64 sub(u64 a, u64 b) const { return a >= b ? a - b : a + n - b; }
    inline u64 mul(u64 a, u64 b) const { return redc(static_cast<u128>(a) * b); }
    inline u64 to_mont(u64 x) const { return mul(x % n, r2); }
    inline u64 from_mont(u64 x) const { return redc(x); }
    inline u64 pow_mont(u64 base_m, u64 exp) const {
        u64 res = one;
        while (exp > 0) {
            if (exp & 1) res = mul(res, base_m);
            base_m = mul(base_m, base_m);
            exp >>= 1;
        }
        return res;
    }
};

struct Mont128 {
    u128 n, n_inv, r2, one;

    explicit Mont128(u128 mod) : n(mod) {
        u128 inv = mod;
        for (int i = 0; i < 6; ++i) inv *= static_cast<u128>(2) - mod * inv;
        n_inv = ~inv + static_cast<u128>(1);
        u128 r_mod = (~mod + static_cast<u128>(1)) % mod;
        one = r_mod;
        u128 cur = r_mod;
        for (int i = 0; i < 128; ++i) {
            cur <<= 1;
            if (cur >= mod) cur -= mod;
        }
        r2 = cur;
    }

    inline u128 redc(u128 hi, u128 lo) const {
        u128 m = lo * n_inv;
        auto [m_hi, m_lo] = mul128(m, n);
        u128 carry = (lo + m_lo < lo) ? 1 : 0;
        u128 u = hi + m_hi + carry;
        return u >= n ? u - n : u;
    }

    inline u128 add(u128 a, u128 b) const { u128 s = a + b; return s >= n ? s - n : s; }
    inline u128 sub(u128 a, u128 b) const { return a >= b ? a - b : a + n - b; }
    inline u128 mul(u128 a, u128 b) const {
        auto [hi, lo] = mul128(a, b);
        return redc(hi, lo);
    }
    inline u128 to_mont(u128 x) const { return mul(x % n, r2); }
    inline u128 from_mont(u128 x) const { return redc(0, x); }
    inline u128 pow_mont(u128 base_m, u64 exp) const {
        u128 res = one;
        while (exp > 0) {
            if (exp & 1) res = mul(res, base_m);
            base_m = mul(base_m, base_m);
            exp >>= 1;
        }
        return res;
    }
};

// ============================================================================
// AVX2 32-Byte-Per-Cycle & SWAR 8-Byte High-Bit (0x80) Sieve Scanner
// ============================================================================
template <typename Callback>
static inline void scan_sieve_highbit(const uint8_t *sieve, size_t len, Callback &&cb) {
    size_t pos = 0;
#ifdef __AVX2__
    for (; pos + 32 <= len; pos += 32) {
        __m256i v = _mm256_loadu_si256(reinterpret_cast<const __m256i *>(sieve + pos));
        u32 mask = static_cast<u32>(_mm256_movemask_epi8(v));
        if (mask == 0) continue;
        while (mask) {
            u32 bit = static_cast<u32>(std::countr_zero(mask));
            mask &= mask - 1;
            if (!cb(static_cast<u32>(pos + bit))) return;
        }
    }
#endif
    for (; pos + 8 <= len; pos += 8) {
        u64 word;
        std::memcpy(&word, sieve + pos, sizeof(u64));
        u64 hit = word & 0x8080808080808080ULL;
        if (hit == 0) continue;
        while (hit) {
            u32 b_idx = static_cast<u32>(std::countr_zero(hit) >> 3);
            hit &= hit - 1;
            if (!cb(static_cast<u32>(pos + b_idx))) return;
        }
    }
    for (; pos < len; ++pos) {
        if (sieve[pos] & 0x80) {
            if (!cb(static_cast<u32>(pos))) return;
        }
    }
}

static u128 quick_fermat(u128 n, int max_steps) {
    u128 a = isqrt_u128(n);
    if (a * a == n) return a;
    a += 1;
    u128 b2 = a * a - n;
    for (int i = 0; i < max_steps; ++i) {
        if (maybe_square_u128(b2)) {
            u128 b = isqrt_u128(b2);
            if (b * b == b2) {
                u128 p = a - b;
                if (p > 1 && p < n) return p;
                return 0;
            }
        }
        b2 += (a << 1) + 1;
        a += 1;
    }
    return 0;
}

static u64 hart_one_line_u64(u64 n, u64 max_k) {
    if (n <= 3) return 0;
    u64 s0 = isqrt_u64(n);
    if (s0 * s0 == n) return s0;
    for (u64 k = 1; k <= max_k; ++k) {
        if (n > (std::numeric_limits<u64>::max() >> 2) / k) break;
        u64 kn4 = (k * n) << 2;
        u64 s = isqrt_u64(kn4);
        if (s * s < kn4) ++s;
        u64 m = static_cast<u64>((static_cast<u128>(s) * s) % kn4);
        if (maybe_square_u64(m)) {
            u64 t = isqrt_u64(m);
            if (t * t == m) {
                u64 g = gcd_u64(n, s > t ? (s - t) : (t - s));
                if (g > 1 && g < n) return g;
            }
        }
    }
    return 0;
}

static u128 cpp_pollard_pm1(u128 n) {
    const bool use64 = (n < (static_cast<u128>(1) << 63));
    for (int bound : {4000, 40000, 200000}) {
        std::vector<uint8_t> is_p(bound + 1, 1);
        is_p[0] = is_p[1] = 0;
        for (int p = 2; p * p <= bound; ++p)
            if (is_p[p])
                for (int m = p * p; m <= bound; m += p) is_p[m] = 0;

        if (use64) {
            u64 n64 = static_cast<u64>(n);
            const Mont64 M(n64);
            u64 a = M.to_mont(2);
            int cnt = 0;
            for (int p = 2; p <= bound; ++p) {
                if (!is_p[p]) continue;
                u64 pk = p;
                while (pk * p <= static_cast<u64>(bound)) pk *= p;
                a = M.pow_mont(a, pk);
                if ((++cnt & 63) == 0) {
                    u64 g = gcd_u64(M.sub(a, M.one), n64);
                    if (g > 1 && g < n64) return g;
                    if (g == n64) break;
                }
            }
            u64 g = gcd_u64(M.sub(a, M.one), n64);
            if (g > 1 && g < n64) return g;
        } else {
            const Mont128 M(n);
            u128 a = M.to_mont(2);
            int cnt = 0;
            for (int p = 2; p <= bound; ++p) {
                if (!is_p[p]) continue;
                u64 pk = p;
                while (pk * p <= static_cast<u64>(bound)) pk *= p;
                a = M.pow_mont(a, pk);
                if ((++cnt & 63) == 0) {
                    u128 g = gcd_u128(M.sub(a, M.one), n);
                    if (g > 1 && g < n) return g;
                    if (g == n) break;
                }
            }
            u128 g = gcd_u128(M.sub(a, M.one), n);
            if (g > 1 && g < n) return g;
        }
    }
    return 0;
}

static u64 squfof_single(u64 n, u64 k, std::atomic<bool> *stop_flag) {
    if (n > std::numeric_limits<u64>::max() / k) return 0;
    u64 kn = k * n;
    u64 s = isqrt_u64(kn);
    if (s * s == kn) {
        u64 g = gcd_u64(s, n);
        return (g > 1 && g < n) ? g : 0;
    }
    u64 P0 = s, Q0 = 1, Q1 = kn - s * s;
    if (Q1 == 0) return 0;

    constexpr u64 max_iter = 1000000;
    for (u64 i = 1; i <= max_iter; ++i) {
        if ((i & 4095) == 0 && stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
        u64 b = (s + P0) / Q1;
        u64 P1 = b * Q1 - P0;
        u64 Q2 = Q0 + b * (P0 - P1);
        if ((i & 1) == 0 && maybe_square_u64(Q1)) {
            u64 r = isqrt_u64(Q1);
            if (r * r == Q1 && r > 1) {
                u64 b0 = (s - P0) / r;
                u64 Pr = b0 * r + P0;
                u64 Qr0 = r;
                u64 Qr1 = (kn - Pr * Pr) / r;
                if (Qr1 == 0) {
                    u64 g = gcd_u64(n, Pr);
                    if (g > 1 && g < n) return g;
                } else {
                    for (u64 j = 0; j < max_iter; ++j) {
                        u64 br = (s + Pr) / Qr1;
                        u64 Pr_next = br * Qr1 - Pr;
                        u64 Qr2 = Qr0 + br * (Pr - Pr_next);
                        if (Pr_next == Pr) {
                            u64 g = gcd_u64(n, Pr);
                            if (g > 1 && g < n) return g;
                            break;
                        }
                        Pr = Pr_next; Qr0 = Qr1; Qr1 = Qr2;
                    }
                }
            }
        }
        P0 = P1; Q0 = Q1; Q1 = Q2;
        if (Q1 == 0) break;
    }
    return 0;
}

static u64 squfof_multi(u64 n, std::atomic<bool> *stop_flag) {
    static constexpr u64 multipliers[] = {1, 3, 5, 7, 11, 15, 21, 33, 35, 55, 77, 105};
    for (u64 k : multipliers) {
        if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
        u64 f = squfof_single(n, k, stop_flag);
        if (f > 1 && f < n) return f;
    }
    return 0;
}

// ============================================================================
// Multi-Core Native C++20 Montgomery ECM (Stage 1 + optional Stage 2 Continuation!)
// ============================================================================
template <typename Mont, typename UInt>
static inline void ecm_xdbl(UInt x, UInt z, UInt a24, const Mont &M, UInt &x2, UInt &z2) {
    UInt u = M.add(x, z); u = M.mul(u, u);
    UInt v = M.sub(x, z); v = M.mul(v, v);
    UInt diff = M.sub(u, v);
    x2 = M.mul(u, v);
    z2 = M.mul(diff, M.add(v, M.mul(a24, diff)));
}

template <typename Mont, typename UInt>
static inline void ecm_xadd(UInt xp, UInt zp, UInt xq, UInt zq, UInt xdiff, UInt zdiff, const Mont &M, UInt &xs, UInt &zs) {
    UInt u = M.mul(M.sub(xp, zp), M.add(xq, zq));
    UInt v = M.mul(M.add(xp, zp), M.sub(xq, zq));
    UInt s = M.add(u, v);
    UInt d = M.sub(u, v);
    xs = M.mul(zdiff, M.mul(s, s));
    zs = M.mul(xdiff, M.mul(d, d));
}

template <typename Mont, typename UInt>
static inline void ecm_ladder(u64 k, UInt x1, UInt z1, UInt a24, const Mont &M, UInt &xout, UInt &zout) {
    if (k == 1) { xout = x1; zout = z1; return; }
    if (k == 2) { ecm_xdbl(x1, z1, a24, M, xout, zout); return; }
    UInt x0 = x1, z0 = z1;
    UInt x2, z2;
    ecm_xdbl(x1, z1, a24, M, x2, z2);
    int top = 63 - std::countl_zero(k);
    for (int bit = top - 1; bit >= 0; --bit) {
        UInt nx0, nz0, nx2, nz2;
        if ((k >> bit) & 1ULL) {
            ecm_xadd(x0, z0, x2, z2, x1, z1, M, nx0, nz0);
            ecm_xdbl(x2, z2, a24, M, nx2, nz2);
        } else {
            ecm_xadd(x0, z0, x2, z2, x1, z1, M, nx2, nz2);
            ecm_xdbl(x0, z0, a24, M, nx0, nz0);
        }
        x0 = nx0; z0 = nz0; x2 = nx2; z2 = nz2;
    }
    xout = x0; zout = z0;
}

template <typename Mont, typename UInt, typename GcdFn>
static UInt ecm_stage2(UInt qx, UInt qz, UInt a24, const Mont &M, UInt n, const std::vector<u64> &s2_primes, GcdFn &&gcd_fn) {
    if (s2_primes.empty()) return 0;
    // Standard Stage 2 continuation: step through primes p_i in (B1, B2] using batched Z-differences
    constexpr int MAX_D = 128; // covers prime gaps up to 256
    std::vector<UInt> dx(MAX_D + 1), dz(MAX_D + 1);
    ecm_xdbl(qx, qz, a24, M, dx[1], dz[1]); // [2]Q
    ecm_xdbl(dx[1], dz[1], a24, M, dx[2], dz[2]); // [4]Q
    for (int d = 3; d <= MAX_D; ++d) {
        ecm_xadd(dx[d - 1], dz[d - 1], dx[1], dz[1], dx[d - 2], dz[d - 2], M, dx[d], dz[d]);
    }

    UInt cur_x, cur_z, prev_x, prev_z;
    u64 p0 = s2_primes[0];
    ecm_ladder(p0, qx, qz, a24, M, cur_x, cur_z);
    ecm_ladder(p0 - 2, qx, qz, a24, M, prev_x, prev_z);

    UInt acc = M.one;
    u64 prev_p = p0;
    for (size_t i = 1; i < s2_primes.size(); ++i) {
        u64 p = s2_primes[i];
        u64 gap = (p - prev_p) >> 1;
        if (gap >= 1 && gap <= MAX_D) {
            // Compute (cur_x * dz[gap] - cur_z * dx[gap]) -> hits factor if [p]Q == O!
            UInt t = M.sub(M.mul(cur_x, dz[gap]), M.mul(cur_z, dx[gap]));
            if (t != 0) acc = M.mul(acc, t);
            // Advance cur_x, cur_z by [2*gap]Q
            UInt nx, nz;
            ecm_ladder(p, qx, qz, a24, M, nx, nz);
            cur_x = nx; cur_z = nz;
        } else {
            ecm_ladder(p, qx, qz, a24, M, cur_x, cur_z);
        }
        prev_p = p;
        if ((i & 31) == 31) {
            UInt g = gcd_fn(acc, n);
            if (g > 1 && g < n) return g;
            if (g == n) return 0;
        }
    }
    UInt g = gcd_fn(acc, n);
    return (g > 1 && g < n) ? g : 0;
}

static u128 cpp_ecm(u128 n, unsigned int num_threads, bool enable_stage2, std::atomic<bool> *external_stop) {
    int bits = bit_length_u128(n);
    int b1 = bits <= 44 ? 600 : (bits <= 64 ? 3000 : 12000);
    int b2 = enable_stage2 ? (b1 * 12) : b1;

    std::vector<uint8_t> is_p(b2 + 1, 1);
    is_p[0] = is_p[1] = 0;
    for (int p = 2; p * p <= b2; ++p)
        if (is_p[p])
            for (int m = p * p; m <= b2; m += p) is_p[m] = 0;

    std::vector<u64> pks;
    std::vector<u64> s2_primes;
    for (int p = 2; p <= b1; ++p) {
        if (!is_p[p]) continue;
        u64 pk = p;
        while (pk * p <= static_cast<u64>(b1)) pk *= p;
        pks.push_back(pk);
    }
    if (enable_stage2) {
        for (int p = b1 + 1; p <= b2; ++p)
            if (is_p[p]) s2_primes.push_back(static_cast<u64>(p));
    }

    const bool use64 = (n < (static_cast<u128>(1) << 63));
    std::atomic<bool> local_found{false};
    std::atomic<int> next_curve{0};
    u128 result = 0;

    auto is_stopped = [&]() -> bool {
        return local_found.load(std::memory_order_relaxed) ||
               (external_stop && external_stop->load(std::memory_order_relaxed));
    };

    unsigned int workers = (bits <= 44) ? 1u : std::max(1u, num_threads);
    std::vector<std::thread> threads;
    threads.reserve(workers);

    for (unsigned int t = 0; t < workers; ++t) {
        threads.emplace_back([&, t]() {
            u64 seed = 0x9E3779B97F4A7C15ULL ^ (static_cast<u64>(t + 1) * 0xBF58476D1CE4E5B9ULL);
            auto next_rand = [&]() -> u64 {
                seed ^= seed >> 12; seed ^= seed << 25; seed ^= seed >> 27;
                return seed * 0x2545F4914F6CDD1DULL;
            };
            if (use64) {
                u64 n64 = static_cast<u64>(n);
                const Mont64 M(n64);
                while (!is_stopped()) {
                    if (next_curve.fetch_add(1, std::memory_order_relaxed) >= 128) break;
                    u64 x = M.to_mont(2 + (next_rand() % (n64 - 3)));
                    u64 z = M.one;
                    u64 a24 = M.to_mont(2 + (next_rand() % (n64 - 3)));
                    bool bad = false;
                    for (size_t i = 0; i < pks.size(); ++i) {
                        ecm_ladder(pks[i], x, z, a24, M, x, z);
                        if ((i & 31) == 31) {
                            if (is_stopped()) return;
                            u64 g = gcd_u64(z, n64);
                            if (g > 1 && g < n64) {
                                if (!local_found.exchange(true, std::memory_order_acq_rel)) result = g;
                                return;
                            }
                            if (g == n64) { bad = true; break; }
                        }
                    }
                    if (bad) continue;
                    u64 g = gcd_u64(z, n64);
                    if (g > 1 && g < n64) {
                        if (!local_found.exchange(true, std::memory_order_acq_rel)) result = g;
                        return;
                    }
                    if (enable_stage2 && g == 1 && !is_stopped()) {
                        u64 g2 = ecm_stage2(x, z, a24, M, n64, s2_primes, gcd_u64);
                        if (g2 > 1 && g2 < n64) {
                            if (!local_found.exchange(true, std::memory_order_acq_rel)) result = g2;
                            return;
                        }
                    }
                }
            } else {
                const Mont128 M(n);
                while (!is_stopped()) {
                    if (next_curve.fetch_add(1, std::memory_order_relaxed) >= 128) break;
                    u128 x = M.to_mont((static_cast<u128>(next_rand()) << 64 | next_rand()) % (n - 3) + 2);
                    u128 z = M.one;
                    u128 a24 = M.to_mont((static_cast<u128>(next_rand()) << 64 | next_rand()) % (n - 3) + 2);
                    bool bad = false;
                    for (size_t i = 0; i < pks.size(); ++i) {
                        ecm_ladder(pks[i], x, z, a24, M, x, z);
                        if ((i & 31) == 31) {
                            if (is_stopped()) return;
                            u128 g = gcd_u128(z, n);
                            if (g > 1 && g < n) {
                                if (!local_found.exchange(true, std::memory_order_acq_rel)) result = g;
                                return;
                            }
                            if (g == n) { bad = true; break; }
                        }
                    }
                    if (bad) continue;
                    u128 g = gcd_u128(z, n);
                    if (g > 1 && g < n) {
                        if (!local_found.exchange(true, std::memory_order_acq_rel)) result = g;
                        return;
                    }
                    if (enable_stage2 && g == 1 && !is_stopped()) {
                        u128 g2 = ecm_stage2(x, z, a24, M, n, s2_primes, gcd_u128);
                        if (g2 > 1 && g2 < n) {
                            if (!local_found.exchange(true, std::memory_order_acq_rel)) result = g2;
                            return;
                        }
                    }
                }
            }
        });
    }

    for (auto &th : threads) th.join();
    return result;
}

// ============================================================================
// Single-Stream & 4-Way ILP Superscalar Montgomery Brent Pollard-Rho
// ============================================================================
static u64 brent_mont64(u64 n, u64 start_c, u64 stride, std::atomic<bool> *stop_flag) {
    const Mont64 M(n);
    constexpr u64 batch_size = 256;
    for (u64 attempt = 0; attempt < 256; ++attempt) {
        if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
        u64 c_raw = (start_c + attempt * stride) % n;
        if (c_raw == 0) c_raw = 1;
        u64 c = M.to_mont(c_raw);
        u64 y = M.to_mont(2 + (start_c % 97));
        u64 r = 1, q = M.one, g = 1, x = y, ys = y;

        while (g == 1) {
            if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
            x = y;
            for (u64 i = 0; i < r; ++i) y = M.add(M.mul(y, y), c);
            u64 k = 0;
            while (k < r && g == 1) {
                if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
                ys = y;
                u64 steps = std::min<u64>(batch_size, r - k);
                for (u64 i = 0; i < steps; ++i) {
                    y = M.add(M.mul(y, y), c);
                    u64 d = abs_diff_u64(x, y);
                    if (d != 0) q = M.mul(q, d);
                }
                g = gcd_u64(q, n);
                k += steps;
            }
            r <<= 1;
        }
        if (g == n) {
            g = 1;
            while (g == 1) {
                ys = M.add(M.mul(ys, ys), c);
                g = gcd_u64(abs_diff_u64(x, ys), n);
            }
        }
        if (g > 1 && g < n) return g;
    }
    return 0;
}

static u64 brent_mont64_x4(u64 n, u64 base_c, std::atomic<bool> *stop_flag) {
    const Mont64 M(n);
    constexpr u64 batch_size = 64;

    u64 c[4], y[4], x[4], ys[4];
    for (int lane = 0; lane < 4; ++lane) {
        u64 cr = (base_c + lane) % n;
        if (cr == 0) cr = 1 + lane;
        c[lane] = M.to_mont(cr);
        y[lane] = M.to_mont(2 + lane * 7);
        x[lane] = y[lane];
        ys[lane] = y[lane];
    }

    u64 r = 1, q = M.one, g = 1;
    while (g == 1) {
        if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
        for (int l = 0; l < 4; ++l) x[l] = y[l];
        for (u64 i = 0; i < r; ++i) {
            y[0] = M.add(M.mul(y[0], y[0]), c[0]);
            y[1] = M.add(M.mul(y[1], y[1]), c[1]);
            y[2] = M.add(M.mul(y[2], y[2]), c[2]);
            y[3] = M.add(M.mul(y[3], y[3]), c[3]);
        }
        u64 k = 0;
        while (k < r && g == 1) {
            if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
            for (int l = 0; l < 4; ++l) ys[l] = y[l];
            u64 steps = std::min<u64>(batch_size, r - k);
            for (u64 i = 0; i < steps; ++i) {
                y[0] = M.add(M.mul(y[0], y[0]), c[0]);
                y[1] = M.add(M.mul(y[1], y[1]), c[1]);
                y[2] = M.add(M.mul(y[2], y[2]), c[2]);
                y[3] = M.add(M.mul(y[3], y[3]), c[3]);

                u64 d0 = abs_diff_u64(x[0], y[0]);
                u64 d1 = abs_diff_u64(x[1], y[1]);
                u64 d2 = abs_diff_u64(x[2], y[2]);
                u64 d3 = abs_diff_u64(x[3], y[3]);

                u64 p01 = (d0 && d1) ? M.mul(d0, d1) : (d0 ? d0 : (d1 ? d1 : M.one));
                u64 p23 = (d2 && d3) ? M.mul(d2, d3) : (d2 ? d2 : (d3 ? d3 : M.one));
                q = M.mul(q, M.mul(p01, p23));
            }
            g = gcd_u64(q, n);
            k += steps;
        }
        r <<= 1;
        if (r > (1ULL << 26)) break;
    }

    if (g > 1 && g < n) return g;
    for (int l = 0; l < 4; ++l) {
        u64 cur = ys[l];
        for (u64 i = 0; i < batch_size * 2; ++i) {
            cur = M.add(M.mul(cur, cur), c[l]);
            u64 gl = gcd_u64(abs_diff_u64(x[l], cur), n);
            if (gl > 1 && gl < n) return gl;
        }
    }
    return brent_mont64(n, base_c + 17, 1, stop_flag);
}

static u128 brent_mont128(u128 n, u64 start_c, u64 stride, std::atomic<bool> *stop_flag) {
    const Mont128 M(n);
    constexpr u64 batch_size = 256;
    for (u64 attempt = 0; attempt < 256; ++attempt) {
        if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
        u128 c_raw = static_cast<u128>(start_c + attempt * stride) % n;
        if (c_raw == 0) c_raw = 1;
        u128 c = M.to_mont(c_raw);
        u128 y = M.to_mont(2 + (start_c % 97));
        u64 r = 1;
        u128 q = M.one, g = 1, x = y, ys = y;

        while (g == 1) {
            if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
            x = y;
            for (u64 i = 0; i < r; ++i) y = M.add(M.mul(y, y), c);
            u64 k = 0;
            while (k < r && g == 1) {
                if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
                ys = y;
                u64 steps = std::min<u64>(batch_size, r - k);
                for (u64 i = 0; i < steps; ++i) {
                    y = M.add(M.mul(y, y), c);
                    u128 d = abs_diff_u128(x, y);
                    if (d != 0) q = M.mul(q, d);
                }
                g = gcd_u128(q, n);
                k += steps;
            }
            r <<= 1;
        }
        if (g == n) {
            g = 1;
            while (g == 1) {
                ys = M.add(M.mul(ys, ys), c);
                g = gcd_u128(abs_diff_u128(x, ys), n);
            }
        }
        if (g > 1 && g < n) return g;
    }
    return 0;
}

static u128 brent_mont128_x4(u128 n, u64 base_c, std::atomic<bool> *stop_flag) {
    const Mont128 M(n);
    constexpr u64 batch_size = 64;

    u128 c[4], y[4], x[4], ys[4];
    for (int lane = 0; lane < 4; ++lane) {
        u128 cr = static_cast<u128>(base_c + lane) % n;
        if (cr == 0) cr = 1 + lane;
        c[lane] = M.to_mont(cr);
        y[lane] = M.to_mont(2 + lane * 7);
        x[lane] = y[lane];
        ys[lane] = y[lane];
    }

    u64 r = 1;
    u128 q = M.one, g = 1;
    while (g == 1) {
        if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
        for (int l = 0; l < 4; ++l) x[l] = y[l];
        for (u64 i = 0; i < r; ++i) {
            y[0] = M.add(M.mul(y[0], y[0]), c[0]);
            y[1] = M.add(M.mul(y[1], y[1]), c[1]);
            y[2] = M.add(M.mul(y[2], y[2]), c[2]);
            y[3] = M.add(M.mul(y[3], y[3]), c[3]);
        }
        u64 k = 0;
        while (k < r && g == 1) {
            if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
            for (int l = 0; l < 4; ++l) ys[l] = y[l];
            u64 steps = std::min<u64>(batch_size, r - k);
            for (u64 i = 0; i < steps; ++i) {
                y[0] = M.add(M.mul(y[0], y[0]), c[0]);
                y[1] = M.add(M.mul(y[1], y[1]), c[1]);
                y[2] = M.add(M.mul(y[2], y[2]), c[2]);
                y[3] = M.add(M.mul(y[3], y[3]), c[3]);

                u128 d0 = abs_diff_u128(x[0], y[0]);
                u128 d1 = abs_diff_u128(x[1], y[1]);
                u128 d2 = abs_diff_u128(x[2], y[2]);
                u128 d3 = abs_diff_u128(x[3], y[3]);

                u128 p01 = (d0 && d1) ? M.mul(d0, d1) : (d0 ? d0 : (d1 ? d1 : M.one));
                u128 p23 = (d2 && d3) ? M.mul(d2, d3) : (d2 ? d2 : (d3 ? d3 : M.one));
                q = M.mul(q, M.mul(p01, p23));
            }
            g = gcd_u128(q, n);
            k += steps;
        }
        r <<= 1;
        if (r > (1ULL << 28)) break;
    }

    if (g > 1 && g < n) return g;
    for (int l = 0; l < 4; ++l) {
        u128 cur = ys[l];
        for (u64 i = 0; i < batch_size * 2; ++i) {
            cur = M.add(M.mul(cur, cur), c[l]);
            u128 gl = gcd_u128(abs_diff_u128(x[l], cur), n);
            if (gl > 1 && gl < n) return gl;
        }
    }
    return brent_mont128(n, base_c + 17, 1, stop_flag);
}

static u64 tonelli_shanks_u64(u64 n_mod_p, u64 p) {
    if (n_mod_p == 0) return 0;
    if (powmod_u64(n_mod_p, (p - 1) >> 1, p) != 1) return UINT64_MAX;
    if ((p & 3) == 3) return powmod_u64(n_mod_p, (p + 1) >> 2, p);

    u64 q = p - 1;
    int s = 0;
    while ((q & 1) == 0) { q >>= 1; ++s; }
    u64 z = 2;
    while (powmod_u64(z, (p - 1) >> 1, p) != p - 1) ++z;

    int m = s;
    u64 c = powmod_u64(z, q, p);
    u64 t = powmod_u64(n_mod_p, q, p);
    u64 r = powmod_u64(n_mod_p, (q + 1) >> 1, p);

    while (t != 1) {
        int i = 1;
        u64 t2 = static_cast<u64>((static_cast<u128>(t) * t) % p);
        while (t2 != 1) { t2 = static_cast<u64>((static_cast<u128>(t2) * t2) % p); ++i; }
        u64 b = powmod_u64(c, 1ULL << (m - i - 1), p);
        m = i;
        c = static_cast<u64>((static_cast<u128>(b) * b) % p);
        t = static_cast<u64>((static_cast<u128>(t) * c) % p);
        r = static_cast<u64>((static_cast<u128>(r) * b) % p);
    }
    return r;
}

static u64 choose_knuth_schroeppel_k(u128 n) {
    static constexpr u64 candidates[] = {1, 3, 5, 7, 11, 13, 15, 17, 19, 21, 23, 29, 31, 33, 35, 37};
    static constexpr u64 test_primes[] = {3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73};
    u64 best_k = 1;
    double best_score = -1e9;
    for (u64 k : candidates) {
        if (n >= (static_cast<u128>(1) << 120) / k) continue;
        u128 kn = n * k;
        double score = -0.5 * std::log(static_cast<double>(k));
        u64 mod8 = static_cast<u64>(kn & 7);
        if (mod8 == 1) score += 2.0 * std::log(2.0);
        else if (mod8 == 5) score += 1.0 * std::log(2.0);
        else if (mod8 == 3 || mod8 == 7) score += 0.5 * std::log(2.0);
        for (u64 p : test_primes) {
            u64 rem = static_cast<u64>(kn % p);
            if (rem == 0) score += std::log(static_cast<double>(p)) / static_cast<double>(p);
            else if (powmod_u64(rem, (p - 1) >> 1, p) == 1)
                score += 2.0 * std::log(static_cast<double>(p)) / static_cast<double>(p - 1);
        }
        if (score > best_score) { best_score = score; best_k = k; }
    }
    return best_k;
}

static inline void sieve_add_unrolled(uint8_t * __restrict sieve, size_t len, size_t off, size_t p, uint8_t log1) {
    size_t i = off;
    size_t p4 = p << 2;
    size_t limit = (len > p4) ? (len - p4) : 0;
    while (i < limit) {
        sieve[i] += log1;
        sieve[i + p] += log1;
        sieve[i + (p << 1)] += log1;
        sieve[i + p + (p << 1)] += log1;
        i += p4;
    }
    while (i < len) {
        sieve[i] += log1;
        i += p;
    }
}

static inline u32 fast_mod_u32(u32 i, u32 p, u32 recip) {
    u32 q = static_cast<u32>((static_cast<u64>(i) * recip) >> 32);
    u32 r = i - q * p;
    return (r >= p) ? (r - p) : r;
}

// ============================================================================
// Multi-Core 1-LP Single-Polynomial Quadratic Sieve (AVX2 32-Byte Scanner)
// ============================================================================
static u128 cpp_quadratic_sieve(u128 n, unsigned int num_threads, std::atomic<bool> *external_stop) {
    u128 root = isqrt_u128(n);
    if (root * root == n) return root;

    double ln_n = std::log(static_cast<double>(n));
    double ln_ln_n = std::max(1.0, std::log(std::max(ln_n, 2.0)));
    double L = std::exp(std::sqrt(ln_n * ln_ln_n));
    int bound = std::clamp(static_cast<int>(std::pow(L, 0.70710678) * 0.85), 80, 35000);
    const u64 lp_bound = static_cast<u64>(bound) * 64ULL;

    std::vector<uint8_t> is_prime(bound + 1, 1);
    is_prime[0] = is_prime[1] = 0;
    for (int p = 2; p * p <= bound; ++p)
        if (is_prime[p])
            for (int m = p * p; m <= bound; m += p) is_prime[m] = 0;

    struct FBPrime { u64 p, r1, r2; uint8_t log1; };
    std::vector<FBPrime> fb;
    fb.reserve(bound / 6);

    for (int p = 2; p <= bound; ++p) {
        if (!is_prime[p]) continue;
        u64 rem = static_cast<u64>(n % static_cast<u64>(p));
        if (rem == 0 && static_cast<u128>(p) < n) return static_cast<u128>(p);
        if (p == 2) {
            fb.push_back({2, 1, UINT64_MAX, 1});
        } else {
            u64 r = tonelli_shanks_u64(rem, static_cast<u64>(p));
            if (r != UINT64_MAX) {
                uint8_t l1 = static_cast<uint8_t>(std::max(1.0, std::round(std::log2(static_cast<double>(p)))));
                fb.push_back({static_cast<u64>(p), r, (r == 0 ? UINT64_MAX : static_cast<u64>(p) - r), l1});
            }
        }
    }

    const size_t fb_len = fb.size();
    if (fb_len == 0) return 0;
    const size_t p_words = (fb_len + 63) / 64;
    size_t sieve_start_idx = 0;
    while (sieve_start_idx < fb_len && fb[sieve_start_idx].p < 19) ++sieve_start_idx;

    struct Relation { u128 x_mont; u64 lp; std::vector<std::pair<u32, uint16_t>> exps; };
    const Mont128 M(n);
    std::mutex mtx;
    std::vector<Relation> relations;
    relations.reserve(fb_len + 64);
    std::unordered_map<u64, Relation> partials;
    std::vector<int> pivot_row(fb_len, -1);
    std::vector<std::vector<u64>> basis_parity, basis_comb;
    std::atomic<bool> local_found{false};
    std::atomic<u64> next_block{0};
    u128 found_factor = 0;

    auto is_stopped = [&]() -> bool {
        return local_found.load(std::memory_order_relaxed) ||
               (external_stop && external_stop->load(std::memory_order_relaxed));
    };

    auto insert_full_relation = [&](u128 x_mont, u64 shared_lp, std::vector<std::pair<u32, uint16_t>> &&exps) {
        std::vector<u64> parity(p_words, 0);
        for (const auto &[j, cnt] : exps)
            if (cnt & 1) parity[j >> 6] |= (1ULL << (j & 63));
        const size_t rel_idx = relations.size();
        relations.push_back({x_mont, shared_lp, std::move(exps)});
        const size_t c_words = (rel_idx + 64) / 64;
        std::vector<u64> comb(c_words, 0);
        comb[rel_idx >> 6] |= (1ULL << (rel_idx & 63));

        bool dependent = true;
        for (size_t w = p_words; w-- > 0;) {
            while (parity[w] != 0) {
                int bit = 63 - std::countl_zero(parity[w]);
                size_t col = (w << 6) + static_cast<size_t>(bit);
                if (pivot_row[col] != -1) {
                    const int r_id = pivot_row[col];
                    const auto &bp = basis_parity[r_id];
                    for (size_t k = 0; k <= w; ++k) parity[k] ^= bp[k];
                    const auto &bc = basis_comb[r_id];
                    if (comb.size() < bc.size()) comb.resize(bc.size(), 0);
                    for (size_t k = 0; k < bc.size(); ++k) comb[k] ^= bc[k];
                } else {
                    pivot_row[col] = static_cast<int>(basis_parity.size());
                    basis_parity.push_back(std::move(parity));
                    basis_comb.push_back(std::move(comb));
                    dependent = false;
                    break;
                }
            }
            if (!dependent) break;
        }
        if (dependent) {
            u128 x_prod_m = M.one, lp_prod_m = M.one;
            std::vector<u32> total_exp(fb_len, 0);
            for (size_t cw = 0; cw < comb.size(); ++cw) {
                u64 mask = comb[cw];
                while (mask) {
                    int b = std::countr_zero(mask);
                    size_t r_idx = (cw << 6) + static_cast<size_t>(b);
                    x_prod_m = M.mul(x_prod_m, relations[r_idx].x_mont);
                    if (relations[r_idx].lp > 1) lp_prod_m = M.mul(lp_prod_m, M.to_mont(relations[r_idx].lp));
                    for (const auto &[fb_i, cnt] : relations[r_idx].exps) total_exp[fb_i] += cnt;
                    mask &= mask - 1;
                }
            }
            u128 y_prod_m = lp_prod_m;
            for (size_t j = 0; j < fb_len; ++j)
                if (total_exp[j] >= 2)
                    y_prod_m = M.mul(y_prod_m, M.pow_mont(M.to_mont(fb[j].p), total_exp[j] >> 1));
            u128 x_val = M.from_mont(x_prod_m), y_val = M.from_mont(y_prod_m);
            u128 g1 = gcd_u128(abs_diff_u128(x_val, y_val), n);
            if (g1 > 1 && g1 < n) { found_factor = g1; local_found.store(true, std::memory_order_release); return; }
            u128 g2 = gcd_u128(M.add(x_val, y_val), n);
            if (g2 > 1 && g2 < n) { found_factor = g2; local_found.store(true, std::memory_order_release); }
        }
    };

    constexpr size_t BLOCK_SIZE = 32768;
    const double tol_log1 = std::max(18.0, std::log2(static_cast<double>(lp_bound)) + 9.0);
    unsigned int workers = (bit_length_u128(n) <= 44) ? 1u : std::max(1u, num_threads);
    std::vector<std::thread> threads;
    threads.reserve(workers);

    for (unsigned int t = 0; t < workers; ++t) {
        threads.emplace_back([&]() {
            std::vector<uint8_t> sieve(BLOCK_SIZE);
            while (!is_stopped()) {
                u64 blk = next_block.fetch_add(1, std::memory_order_relaxed);
                if (blk >= 6000) break;
                u64 start = 1 + blk * BLOCK_SIZE;

                u128 mid_x = root + start + (BLOCK_SIZE >> 1);
                u128 mid_q = mid_x * mid_x - n;
                int target = static_cast<int>(std::log2(std::max(static_cast<double>(mid_q), 2.0)) - tol_log1);
                uint8_t base_val = (target <= 0) ? 128 : (target >= 120 ? 8 : static_cast<uint8_t>(128 - target));
                std::memset(sieve.data(), base_val, BLOCK_SIZE);

                for (size_t j = sieve_start_idx; j < fb_len; ++j) {
                    const auto &fp = fb[j];
                    u64 base_mod = static_cast<u64>((root + start) % fp.p);
                    u64 off1 = (fp.r1 >= base_mod) ? (fp.r1 - base_mod) : (fp.r1 + fp.p - base_mod);
                    sieve_add_unrolled(sieve.data(), BLOCK_SIZE, off1, fp.p, fp.log1);
                    if (fp.r2 != UINT64_MAX && fp.r2 != fp.r1) {
                        u64 off2 = (fp.r2 >= base_mod) ? (fp.r2 - base_mod) : (fp.r2 + fp.p - base_mod);
                        sieve_add_unrolled(sieve.data(), BLOCK_SIZE, off2, fp.p, fp.log1);
                    }
                }

                scan_sieve_highbit(sieve.data(), BLOCK_SIZE, [&](u32 i) -> bool {
                    if (is_stopped()) return false;
                    u128 x_val = root + start + i;
                    u128 rem = x_val * x_val - n;
                    if (rem == 0) return true;

                    std::vector<std::pair<u32, uint16_t>> exps;
                    int tz = ctz_u128(rem);
                    if (tz > 0) { rem >>= tz; exps.emplace_back(0, static_cast<uint16_t>(tz)); }

                    size_t j = 1;
                    while (j < fb_len && (rem >> 64) != 0) {
                        u64 p = fb[j].p;
                        if (rem % p == 0) {
                            uint16_t cnt = 0;
                            do { rem /= p; ++cnt; } while (rem % p == 0);
                            exps.emplace_back(static_cast<u32>(j), cnt);
                        }
                        ++j;
                    }
                    if ((rem >> 64) == 0) {
                        u64 rem64 = static_cast<u64>(rem);
                        for (; j < fb_len && rem64 > 1; ++j) {
                            u64 p = fb[j].p;
                            if (rem64 % p == 0) {
                                uint16_t cnt = 0;
                                do { rem64 /= p; ++cnt; } while (rem64 % p == 0);
                                exps.emplace_back(static_cast<u32>(j), cnt);
                            }
                        }
                        rem = rem64;
                    }

                    if (rem == 1) {
                        std::lock_guard<std::mutex> lk(mtx);
                        if (!is_stopped()) insert_full_relation(M.to_mont(x_val % n), 1, std::move(exps));
                    } else if (rem <= lp_bound) {
                        u64 L = static_cast<u64>(rem);
                        u128 xm = M.to_mont(x_val % n);
                        std::lock_guard<std::mutex> lk(mtx);
                        if (is_stopped()) return false;
                        auto it = partials.find(L);
                        if (it == partials.end()) {
                            partials.emplace(L, Relation{xm, L, std::move(exps)});
                        } else {
                            u128 comb_xm = M.mul(xm, it->second.x_mont);
                            std::vector<std::pair<u32, uint16_t>> merged = it->second.exps;
                            for (const auto &[idx_j, cnt] : exps) {
                                bool found_e = false;
                                for (auto &m_pair : merged) {
                                    if (m_pair.first == idx_j) { m_pair.second += cnt; found_e = true; break; }
                                }
                                if (!found_e) merged.emplace_back(idx_j, cnt);
                            }
                            insert_full_relation(comb_xm, L, std::move(merged));
                        }
                    }
                    return !is_stopped();
                });
            }
        });
    }

    for (auto &th : threads) th.join();
    return found_factor;
}

// ============================================================================
// Multi-Core 1-LP MPQS (A = q^2) with AVX2 32-Byte Scanner
// ============================================================================
static u128 cpp_mpqs(u128 orig_n, unsigned int num_threads, std::atomic<bool> *external_stop) {
    u128 root_orig = isqrt_u128(orig_n);
    if (root_orig * root_orig == orig_n) return root_orig;

    u64 ks_k = choose_knuth_schroeppel_k(orig_n);
    u128 kn = orig_n * static_cast<u128>(ks_k);
    if (kn >= (static_cast<u128>(1) << 122)) { ks_k = 1; kn = orig_n; }

    int bits = bit_length_u128(kn);
    double ln_n = std::log(static_cast<double>(kn));
    double ln_ln_n = std::max(1.0, std::log(std::max(ln_n, 2.0)));
    double L = std::exp(std::sqrt(ln_n * ln_ln_n));
    int bound = std::clamp(static_cast<int>(std::pow(L, 0.70710678) * 0.85), 80, 38000);
    const u64 lp_bound = static_cast<u64>(bound) * 64ULL;

    const i64 M_half = (bits <= 44) ? 2048 : ((bits <= 68) ? 8192 : 16384);
    const size_t SIEVE_LEN = static_cast<size_t>(2 * M_half);

    std::vector<uint8_t> is_prime(bound + 1, 1);
    is_prime[0] = is_prime[1] = 0;
    for (int p = 2; p * p <= bound; ++p)
        if (is_prime[p])
            for (int m = p * p; m <= bound; m += p) is_prime[m] = 0;

    struct FBPrime { u64 p, r1, r2; uint8_t log1; };
    std::vector<FBPrime> fb;
    fb.reserve(bound / 6);

    for (int p = 2; p <= bound; ++p) {
        if (!is_prime[p]) continue;
        if (orig_n % static_cast<u64>(p) == 0 && static_cast<u128>(p) < orig_n) return static_cast<u128>(p);
        u64 rem = static_cast<u64>(kn % static_cast<u64>(p));
        if (p == 2) {
            fb.push_back({2, 1, UINT64_MAX, 1});
        } else {
            u64 r = tonelli_shanks_u64(rem, static_cast<u64>(p));
            if (r != UINT64_MAX) {
                uint8_t l1 = static_cast<uint8_t>(std::max(1.0, std::round(std::log2(static_cast<double>(p)))));
                fb.push_back({static_cast<u64>(p), r, (r == 0 ? UINT64_MAX : static_cast<u64>(p) - r), l1});
            }
        }
    }

    const size_t fb_len = fb.size();
    if (fb_len == 0) return 0;
    const size_t num_cols = fb_len + 1;
    const size_t p_words = (num_cols + 63) / 64;
    size_t sieve_start_idx = 0;
    while (sieve_start_idx < fb_len && fb[sieve_start_idx].p < 19) ++sieve_start_idx;

    double target_A = std::sqrt(2.0 * static_cast<double>(kn)) / static_cast<double>(M_half);
    u64 start_q = std::max<u64>(static_cast<u64>(bound) + 2, static_cast<u64>(std::sqrt(std::max(target_A, 49.0))));
    if ((start_q & 1) == 0) ++start_q;

    struct Relation { u128 x_mont, rhs_mont; std::vector<std::pair<u32, uint16_t>> exps; };
    const Mont128 M(orig_n);
    std::mutex mtx;
    std::vector<Relation> relations;
    relations.reserve(num_cols + 64);
    std::unordered_map<u64, Relation> partials;
    std::vector<int> pivot_row(num_cols, -1);
    std::vector<std::vector<u64>> basis_parity, basis_comb;
    std::atomic<bool> local_found{false};
    std::atomic<u64> next_q_cand{start_q};
    u128 found_factor = 0;

    auto is_stopped = [&]() -> bool {
        return local_found.load(std::memory_order_relaxed) ||
               (external_stop && external_stop->load(std::memory_order_relaxed));
    };

    auto insert_full_relation = [&](u128 x_mont, u128 rhs_mont, std::vector<std::pair<u32, uint16_t>> &&exps) {
        std::vector<u64> parity(p_words, 0);
        for (const auto &[col, cnt] : exps)
            if (cnt & 1) parity[col >> 6] |= (1ULL << (col & 63));
        const size_t rel_idx = relations.size();
        relations.push_back({x_mont, rhs_mont, std::move(exps)});
        const size_t c_words = (rel_idx + 64) / 64;
        std::vector<u64> comb(c_words, 0);
        comb[rel_idx >> 6] |= (1ULL << (rel_idx & 63));

        bool dependent = true;
        for (size_t w = p_words; w-- > 0;) {
            while (parity[w] != 0) {
                int bit = 63 - std::countl_zero(parity[w]);
                size_t col = (w << 6) + static_cast<size_t>(bit);
                if (pivot_row[col] != -1) {
                    const int r_id = pivot_row[col];
                    const auto &bp = basis_parity[r_id];
                    for (size_t k = 0; k <= w; ++k) parity[k] ^= bp[k];
                    const auto &bc = basis_comb[r_id];
                    if (comb.size() < bc.size()) comb.resize(bc.size(), 0);
                    for (size_t k = 0; k < bc.size(); ++k) comb[k] ^= bc[k];
                } else {
                    pivot_row[col] = static_cast<int>(basis_parity.size());
                    basis_parity.push_back(std::move(parity));
                    basis_comb.push_back(std::move(comb));
                    dependent = false;
                    break;
                }
            }
            if (!dependent) break;
        }
        if (dependent) {
            u128 x_prod_m = M.one, y_prod_m = M.one;
            std::vector<u32> total_exp(fb_len, 0);
            for (size_t cw = 0; cw < comb.size(); ++cw) {
                u64 mask = comb[cw];
                while (mask) {
                    int b = std::countr_zero(mask);
                    size_t r_idx = (cw << 6) + static_cast<size_t>(b);
                    x_prod_m = M.mul(x_prod_m, relations[r_idx].x_mont);
                    y_prod_m = M.mul(y_prod_m, relations[r_idx].rhs_mont);
                    for (const auto &[col, cnt] : relations[r_idx].exps)
                        if (col >= 1) total_exp[col - 1] += cnt;
                    mask &= mask - 1;
                }
            }
            for (size_t j = 0; j < fb_len; ++j)
                if (total_exp[j] >= 2)
                    y_prod_m = M.mul(y_prod_m, M.pow_mont(M.to_mont(fb[j].p), total_exp[j] >> 1));
            u128 x_val = M.from_mont(x_prod_m), y_val = M.from_mont(y_prod_m);
            u128 g1 = gcd_u128(abs_diff_u128(x_val, y_val), orig_n);
            if (g1 > 1 && g1 < orig_n) { found_factor = g1; local_found.store(true, std::memory_order_release); return; }
            u128 g2 = gcd_u128(M.add(x_val, y_val), orig_n);
            if (g2 > 1 && g2 < orig_n) { found_factor = g2; local_found.store(true, std::memory_order_release); }
        }
    };

    const double tol_log1 = std::max(18.0, std::log2(static_cast<double>(lp_bound)) + 9.0);
    double typical_R = static_cast<double>(M_half) * std::sqrt(0.5 * static_cast<double>(kn));
    int target = static_cast<int>(std::log2(std::max(typical_R, 2.0)) - tol_log1);
    const uint8_t base_val = (target <= 0) ? 128 : (target >= 120 ? 8 : static_cast<uint8_t>(128 - target));

    unsigned int workers = (bits <= 48) ? 1u : std::max(1u, num_threads);
    std::vector<std::thread> threads;
    threads.reserve(workers);

    for (unsigned int t = 0; t < workers; ++t) {
        threads.emplace_back([&]() {
            std::vector<uint8_t> sieve(SIEVE_LEN);
            while (!is_stopped()) {
                u64 q = 0, b0 = 0;
                while (!is_stopped()) {
                    u64 cand = next_q_cand.fetch_add(2, std::memory_order_relaxed);
                    if (cand > start_q + 2000000ULL) return;
                    if (!is_prime_u64(cand)) continue;
                    if (orig_n % cand == 0 && static_cast<u128>(cand) < orig_n) {
                        std::lock_guard<std::mutex> lk(mtx);
                        found_factor = cand;
                        local_found.store(true, std::memory_order_release);
                        return;
                    }
                    u64 kn_mod_q = static_cast<u64>(kn % cand);
                    if (kn_mod_q == 0) continue;
                    u64 r = tonelli_shanks_u64(kn_mod_q, cand);
                    if (r != UINT64_MAX && r != 0) { q = cand; b0 = r; break; }
                }
                if (q == 0 || is_stopped()) break;

                u128 A = static_cast<u128>(q) * q;
                u128 diff = (kn >= static_cast<u128>(b0) * b0) ? (kn - static_cast<u128>(b0) * b0) : 0;
                u64 t_q = static_cast<u64>((diff / q) % q);
                u64 inv_2b0 = powmod_u64((2ULL * b0) % q, q - 2, q);
                u64 h = static_cast<u64>((static_cast<u128>(t_q) * inv_2b0) % q);
                u128 B = static_cast<u128>(b0) + static_cast<u128>(q) * h;

                i128 b2_minus_kn = static_cast<i128>(B) * static_cast<i128>(B) - static_cast<i128>(kn);
                if (b2_minus_kn % static_cast<i128>(A) != 0) continue;

                std::memset(sieve.data(), base_val, SIEVE_LEN);
                for (size_t j = sieve_start_idx; j < fb_len; ++j) {
                    const auto &fp = fb[j];
                    u64 p = fp.p;
                    u64 a_mod = static_cast<u64>(A % p);
                    if (a_mod == 0) continue;
                    u64 a_inv = powmod_u64(a_mod, p - 2, p);
                    u64 b_mod = static_cast<u64>(B % p);

                    u64 s1 = static_cast<u64>((static_cast<u128>((fp.r1 + p - b_mod) % p) * a_inv) % p);
                    u64 off1 = (s1 + static_cast<u64>(M_half % static_cast<i64>(p))) % p;
                    sieve_add_unrolled(sieve.data(), SIEVE_LEN, off1, p, fp.log1);
                    if (fp.r2 != UINT64_MAX && fp.r2 != fp.r1) {
                        u64 s2 = static_cast<u64>((static_cast<u128>((fp.r2 + p - b_mod) % p) * a_inv) % p);
                        u64 off2 = (s2 + static_cast<u64>(M_half % static_cast<i64>(p))) % p;
                        sieve_add_unrolled(sieve.data(), SIEVE_LEN, off2, p, fp.log1);
                    }
                }

                const u128 q_mont = M.to_mont(q);
                scan_sieve_highbit(sieve.data(), SIEVE_LEN, [&](u32 i) -> bool {
                    if (is_stopped()) return false;
                    i64 x = static_cast<i64>(i) - M_half;
                    i128 ax_plus_b = static_cast<i128>(A) * x + static_cast<i128>(B);
                    i128 q_full = ax_plus_b * ax_plus_b - static_cast<i128>(kn);
                    i128 r_signed = q_full / static_cast<i128>(A);
                    if (r_signed == 0) return true;

                    bool is_neg = (r_signed < 0);
                    u128 rem = is_neg ? static_cast<u128>(-r_signed) : static_cast<u128>(r_signed);

                    std::vector<std::pair<u32, uint16_t>> exps;
                    if (is_neg) exps.emplace_back(0, 1);
                    int tz = ctz_u128(rem);
                    if (tz > 0) { rem >>= tz; exps.emplace_back(1, static_cast<uint16_t>(tz)); }

                    size_t j = 1;
                    while (j < fb_len && (rem >> 64) != 0) {
                        u64 p = fb[j].p;
                        if (rem % p == 0) {
                            uint16_t cnt = 0;
                            do { rem /= p; ++cnt; } while (rem % p == 0);
                            exps.emplace_back(static_cast<u32>(j + 1), cnt);
                        }
                        ++j;
                    }
                    if ((rem >> 64) == 0) {
                        u64 rem64 = static_cast<u64>(rem);
                        for (; j < fb_len && rem64 > 1; ++j) {
                            u64 p = fb[j].p;
                            if (rem64 % p == 0) {
                                uint16_t cnt = 0;
                                do { rem64 /= p; ++cnt; } while (rem64 % p == 0);
                                exps.emplace_back(static_cast<u32>(j + 1), cnt);
                            }
                        }
                        rem = rem64;
                    }

                    if (rem == 1 || rem <= lp_bound) {
                        u128 x_mod_n = (ax_plus_b >= 0)
                                           ? (static_cast<u128>(ax_plus_b) % orig_n)
                                           : ((orig_n - (static_cast<u128>(-ax_plus_b) % orig_n)) % orig_n);
                        u128 xm = M.to_mont(x_mod_n);

                        if (rem == 1) {
                            std::lock_guard<std::mutex> lk(mtx);
                            if (!is_stopped()) insert_full_relation(xm, q_mont, std::move(exps));
                        } else {
                            u64 L = static_cast<u64>(rem);
                            std::lock_guard<std::mutex> lk(mtx);
                            if (is_stopped()) return false;
                            auto it = partials.find(L);
                            if (it == partials.end()) {
                                partials.emplace(L, Relation{xm, q_mont, std::move(exps)});
                            } else {
                                u128 comb_xm = M.mul(xm, it->second.x_mont);
                                u128 comb_rhs = M.mul(M.mul(q_mont, it->second.rhs_mont), M.to_mont(L));
                                std::vector<std::pair<u32, uint16_t>> merged = it->second.exps;
                                for (const auto &[col, cnt] : exps) {
                                    bool found_e = false;
                                    for (auto &m_pair : merged) {
                                        if (m_pair.first == col) { m_pair.second += cnt; found_e = true; break; }
                                    }
                                    if (!found_e) merged.emplace_back(col, cnt);
                                }
                                insert_full_relation(comb_xm, comb_rhs, std::move(merged));
                            }
                        }
                    }
                    return !is_stopped();
                });
            }
        });
    }

    for (auto &th : threads) th.join();
    return found_factor;
}

// ============================================================================
// TRUE Self-Initializing Quadratic Sieve (SIQS) with AVX2 32-Byte Scanner
// + Gray-Code O(1) Poly Switch + Barrett u64 Trial Div + Thread-Local Batching
// ============================================================================
static u128 cpp_siqs(u128 orig_n, unsigned int num_threads, std::atomic<bool> *external_stop) {
    u128 root_orig = isqrt_u128(orig_n);
    if (root_orig * root_orig == orig_n) return root_orig;

    if (bit_length_u128(orig_n) < 40) return cpp_quadratic_sieve(orig_n, 1, external_stop);

    u64 ks_k = choose_knuth_schroeppel_k(orig_n);
    u128 kn = orig_n * static_cast<u128>(ks_k);
    if (kn >= (static_cast<u128>(1) << 122)) { ks_k = 1; kn = orig_n; }

    int bits = bit_length_u128(kn);
    double ln_n = std::log(static_cast<double>(kn));
    double ln_ln_n = std::max(1.0, std::log(std::max(ln_n, 2.0)));
    double L = std::exp(std::sqrt(ln_n * ln_ln_n));
    int bound = std::clamp(static_cast<int>(std::pow(L, 0.70710678) * 0.85), 120, 42000);
    const u64 lp_bound = static_cast<u64>(bound) * 64ULL;

    const i64 M_half = (bits <= 52) ? 2048 : ((bits <= 72) ? 8192 : 16384);
    const size_t SIEVE_LEN = static_cast<size_t>(2 * M_half);

    std::vector<uint8_t> is_prime(bound + 1, 1);
    is_prime[0] = is_prime[1] = 0;
    for (int p = 2; p * p <= bound; ++p)
        if (is_prime[p])
            for (int m = p * p; m <= bound; m += p) is_prime[m] = 0;

    struct FBPrime { u64 p, r1, r2; u32 recip; uint8_t log1; };
    std::vector<FBPrime> fb;
    fb.reserve(bound / 6);

    for (int p = 2; p <= bound; ++p) {
        if (!is_prime[p]) continue;
        if (orig_n % static_cast<u64>(p) == 0 && static_cast<u128>(p) < orig_n) return static_cast<u128>(p);
        u64 rem = static_cast<u64>(kn % static_cast<u64>(p));
        u32 rec = static_cast<u32>((1ULL << 32) / static_cast<u64>(p));
        if (p == 2) {
            fb.push_back({2, 1, UINT64_MAX, rec, 1});
        } else {
            u64 r = tonelli_shanks_u64(rem, static_cast<u64>(p));
            if (r != UINT64_MAX && r != 0) {
                uint8_t l1 = static_cast<uint8_t>(std::max(1.0, std::round(std::log2(static_cast<double>(p)))));
                fb.push_back({static_cast<u64>(p), r, static_cast<u64>(p) - r, rec, l1});
            }
        }
    }

    const size_t fb_len = fb.size();
    if (fb_len < 16) return cpp_mpqs(orig_n, num_threads, external_stop);

    const size_t num_cols = fb_len + 1;
    const size_t p_words = (num_cols + 63) / 64;
    size_t sieve_start_idx = 0;
    while (sieve_start_idx < fb_len && fb[sieve_start_idx].p < 19) ++sieve_start_idx;

    double target_A = std::sqrt(2.0 * static_cast<double>(kn)) / static_cast<double>(M_half);
    int s = (bits <= 56) ? 2 : ((bits <= 76) ? 3 : ((bits <= 96) ? 4 : 5));
    double q_ideal = std::pow(std::max(target_A, 49.0), 1.0 / static_cast<double>(s));

    size_t mid_idx = 1;
    while (mid_idx + 1 < fb_len && static_cast<double>(fb[mid_idx].p) < q_ideal) ++mid_idx;
    size_t win_lo = (mid_idx > 10) ? (mid_idx - 10) : 1;
    size_t win_hi = std::min(fb_len - 1, mid_idx + 18);
    if (win_hi - win_lo + 1 < static_cast<size_t>(s + 2)) { win_lo = 1; win_hi = fb_len - 1; }

    struct Relation { u128 x_mont, lp_mont; std::vector<std::pair<u32, uint16_t>> exps; };
    struct PendingRel { u128 xm; u64 lp; std::vector<std::pair<u32, uint16_t>> exps; };

    const Mont128 M(orig_n);
    std::mutex mtx;
    std::vector<Relation> relations;
    relations.reserve(num_cols + 64);
    std::unordered_map<u64, Relation> partials;
    std::vector<int> pivot_row(num_cols, -1);
    std::vector<std::vector<u64>> basis_parity, basis_comb;
    std::atomic<bool> local_found{false};
    std::atomic<u64> poly_seed{1};
    u128 found_factor = 0;

    auto is_stopped = [&]() -> bool {
        return local_found.load(std::memory_order_relaxed) ||
               (external_stop && external_stop->load(std::memory_order_relaxed));
    };

    auto insert_full_relation = [&](u128 x_mont, u128 lp_mont, std::vector<std::pair<u32, uint16_t>> &&exps) {
        std::vector<u64> parity(p_words, 0);
        for (const auto &[col, cnt] : exps)
            if (cnt & 1) parity[col >> 6] |= (1ULL << (col & 63));
        const size_t rel_idx = relations.size();
        relations.push_back({x_mont, lp_mont, std::move(exps)});
        const size_t c_words = (rel_idx + 64) / 64;
        std::vector<u64> comb(c_words, 0);
        comb[rel_idx >> 6] |= (1ULL << (rel_idx & 63));

        bool dependent = true;
        for (size_t w = p_words; w-- > 0;) {
            while (parity[w] != 0) {
                int bit = 63 - std::countl_zero(parity[w]);
                size_t col = (w << 6) + static_cast<size_t>(bit);
                if (pivot_row[col] != -1) {
                    const int r_id = pivot_row[col];
                    const auto &bp = basis_parity[r_id];
                    for (size_t k = 0; k <= w; ++k) parity[k] ^= bp[k];
                    const auto &bc = basis_comb[r_id];
                    if (comb.size() < bc.size()) comb.resize(bc.size(), 0);
                    for (size_t k = 0; k < bc.size(); ++k) comb[k] ^= bc[k];
                } else {
                    pivot_row[col] = static_cast<int>(basis_parity.size());
                    basis_parity.push_back(std::move(parity));
                    basis_comb.push_back(std::move(comb));
                    dependent = false;
                    break;
                }
            }
            if (!dependent) break;
        }
        if (dependent) {
            u128 x_prod_m = M.one, y_prod_m = M.one;
            std::vector<u32> total_exp(fb_len, 0);
            for (size_t cw = 0; cw < comb.size(); ++cw) {
                u64 mask = comb[cw];
                while (mask) {
                    int b = std::countr_zero(mask);
                    size_t r_idx = (cw << 6) + static_cast<size_t>(b);
                    x_prod_m = M.mul(x_prod_m, relations[r_idx].x_mont);
                    y_prod_m = M.mul(y_prod_m, relations[r_idx].lp_mont);
                    for (const auto &[col, cnt] : relations[r_idx].exps)
                        if (col >= 1) total_exp[col - 1] += cnt;
                    mask &= mask - 1;
                }
            }
            for (size_t j = 0; j < fb_len; ++j)
                if (total_exp[j] >= 2)
                    y_prod_m = M.mul(y_prod_m, M.pow_mont(M.to_mont(fb[j].p), total_exp[j] >> 1));
            u128 x_val = M.from_mont(x_prod_m), y_val = M.from_mont(y_prod_m);
            u128 g1 = gcd_u128(abs_diff_u128(x_val, y_val), orig_n);
            if (g1 > 1 && g1 < orig_n) { found_factor = g1; local_found.store(true, std::memory_order_release); return; }
            u128 g2 = gcd_u128(M.add(x_val, y_val), orig_n);
            if (g2 > 1 && g2 < orig_n) { found_factor = g2; local_found.store(true, std::memory_order_release); }
        }
    };

    auto flush_batch = [&](std::vector<PendingRel> &batch) {
        if (batch.empty()) return;
        std::lock_guard<std::mutex> lk(mtx);
        for (auto &pr : batch) {
            if (is_stopped()) break;
            if (pr.lp == 1) {
                insert_full_relation(pr.xm, M.one, std::move(pr.exps));
            } else {
                auto it = partials.find(pr.lp);
                if (it == partials.end()) {
                    partials.emplace(pr.lp, Relation{pr.xm, M.one, std::move(pr.exps)});
                } else {
                    u128 comb_xm = M.mul(pr.xm, it->second.x_mont);
                    u128 comb_lp = M.to_mont(pr.lp);
                    std::vector<std::pair<u32, uint16_t>> merged = it->second.exps;
                    for (const auto &[col, cnt] : pr.exps) {
                        bool found_e = false;
                        for (auto &m_pair : merged) {
                            if (m_pair.first == col) { m_pair.second += cnt; found_e = true; break; }
                        }
                        if (!found_e) merged.emplace_back(col, cnt);
                    }
                    insert_full_relation(comb_xm, comb_lp, std::move(merged));
                }
            }
        }
        batch.clear();
    };

    const double tol_log1 = std::max(16.0, std::log2(static_cast<double>(lp_bound)) + 6.5);
    unsigned int workers = (bits <= 52) ? 1u : std::max(1u, num_threads);
    std::vector<std::thread> threads;
    threads.reserve(workers);

    for (unsigned int t = 0; t < workers; ++t) {
        threads.emplace_back([&]() {
            std::vector<uint8_t> sieve(SIEVE_LEN);
            std::vector<u64> sol1(fb_len), sol2(fb_len);
            std::vector<uint8_t> is_in_A(fb_len, 0);
            std::vector<size_t> active_j;
            active_j.reserve(fb_len);
            std::vector<std::vector<u64>> B_ainv2(std::max(1, s - 1), std::vector<u64>(fb_len, 0));
            std::vector<PendingRel> local_batch;
            local_batch.reserve(32);

            while (!is_stopped()) {
                u64 seed = poly_seed.fetch_add(1, std::memory_order_relaxed);
                if (seed > 6000ULL) break;

                u64 rng = seed * 0x9E3779B97F4A7C15ULL + 0xBF58476D1CE4E5B9ULL;
                auto next_r = [&]() -> u64 {
                    rng ^= rng >> 12; rng ^= rng << 25; rng ^= rng >> 27;
                    return rng * 0x2545F4914F6CDD1DULL;
                };

                std::vector<size_t> q_idx;
                q_idx.reserve(s);
                size_t win_sz = win_hi - win_lo + 1;
                for (int tries = 0; tries < 64 && static_cast<int>(q_idx.size()) < s; ++tries) {
                    size_t idx = win_lo + (next_r() % win_sz);
                    if (std::find(q_idx.begin(), q_idx.end(), idx) == q_idx.end()) q_idx.push_back(idx);
                }
                if (static_cast<int>(q_idx.size()) < s) continue;

                u128 A = 1;
                bool overflow_A = false;
                for (size_t idx : q_idx) {
                    if (A > (static_cast<u128>(1) << 110) / fb[idx].p) { overflow_A = true; break; }
                    A *= fb[idx].p;
                }
                if (overflow_A || A < 9) continue;

                double r_est = std::max(0.30 * static_cast<double>(A) * static_cast<double>(M_half) * static_cast<double>(M_half),
                                        static_cast<double>(kn) / static_cast<double>(A));
                int target = static_cast<int>(std::log2(std::max(r_est, 2.0)) - tol_log1);
                const uint8_t base_val = (target <= 4) ? 124 : (target >= 120 ? 8 : static_cast<uint8_t>(128 - target));

                std::fill(is_in_A.begin(), is_in_A.end(), 0);
                for (size_t idx : q_idx) is_in_A[idx] = 1;

                // Build compact branchless active_j list (no is_in_A branch in hot loops!)
                active_j.clear();
                for (size_t j = sieve_start_idx; j < fb_len; ++j)
                    if (!is_in_A[j]) active_j.push_back(j);

                std::vector<i128> B_vec(s);
                i128 B = 0;
                for (int m = 0; m < s; ++m) {
                    u64 q = fb[q_idx[m]].p;
                    u128 A_m = A / q;
                    u64 t_m = fb[q_idx[m]].r1;
                    u64 inv = powmod_u64(static_cast<u64>(A_m % q), q - 2, q);
                    u64 gamma = static_cast<u64>((static_cast<u128>(t_m) * inv) % q);
                    if (gamma > (q >> 1)) gamma = q - gamma;
                    B_vec[m] = static_cast<i128>(A_m) * static_cast<i128>(gamma);
                    B += B_vec[m];
                }

                for (size_t j : active_j) {
                    u64 p = fb[j].p;
                    u64 a_inv = powmod_u64(static_cast<u64>(A % p), p - 2, p);
                    i128 b_rem_s = B % static_cast<i128>(p);
                    u64 b_mod = static_cast<u64>(b_rem_s >= 0 ? b_rem_s : b_rem_s + static_cast<i128>(p));
                    u64 m_mod = static_cast<u64>(M_half % static_cast<i64>(p));

                    u64 r1_s = static_cast<u64>((static_cast<u128>((fb[j].r1 + p - b_mod) % p) * a_inv) % p);
                    u64 r2_s = static_cast<u64>((static_cast<u128>((fb[j].r2 + p - b_mod) % p) * a_inv) % p);
                    sol1[j] = (r1_s + m_mod) % p;
                    sol2[j] = (r2_s + m_mod) % p;

                    for (int v = 0; v < s - 1; ++v) {
                        u64 bv_mod = static_cast<u64>(static_cast<u128>(B_vec[v + 1]) % p);
                        B_ainv2[v][j] = static_cast<u64>((static_cast<u128>((2ULL * bv_mod) % p) * a_inv) % p);
                    }
                }

                const u32 num_polys = 1U << (s - 1);
                for (u32 poly = 0; poly < num_polys; ++poly) {
                    if (is_stopped()) return;

                    if (poly > 0) {
                        u32 g_prev = (poly - 1) ^ ((poly - 1) >> 1);
                        u32 g_curr = poly ^ (poly >> 1);
                        int v = std::countr_zero(g_prev ^ g_curr);
                        bool add_delta = ((g_curr >> v) & 1U) != 0;
                        const auto &delta = B_ainv2[v];

                        if (add_delta) {
                            B -= 2 * B_vec[v + 1];
                            for (size_t j : active_j) {
                                u64 p = fb[j].p, d = delta[j];
                                u64 s1 = sol1[j] + d; sol1[j] = (s1 >= p) ? (s1 - p) : s1;
                                u64 s2 = sol2[j] + d; sol2[j] = (s2 >= p) ? (s2 - p) : s2;
                            }
                        } else {
                            B += 2 * B_vec[v + 1];
                            for (size_t j : active_j) {
                                u64 p = fb[j].p, d = delta[j];
                                sol1[j] = (sol1[j] >= d) ? (sol1[j] - d) : (sol1[j] + p - d);
                                sol2[j] = (sol2[j] >= d) ? (sol2[j] - d) : (sol2[j] + p - d);
                            }
                        }
                    }

                    std::memset(sieve.data(), base_val, SIEVE_LEN);
                    for (size_t j : active_j) {
                        u64 p = fb[j].p;
                        uint8_t l1 = fb[j].log1;
                        sieve_add_unrolled(sieve.data(), SIEVE_LEN, sol1[j], p, l1);
                        if (sol2[j] != sol1[j]) sieve_add_unrolled(sieve.data(), SIEVE_LEN, sol2[j], p, l1);
                    }

                    scan_sieve_highbit(sieve.data(), SIEVE_LEN, [&](u32 i) -> bool {
                        if (is_stopped()) return false;

                        i64 x = static_cast<i64>(i) - M_half;
                        i128 ax_plus_b = static_cast<i128>(A) * x + B;
                        i128 q_full = ax_plus_b * ax_plus_b - static_cast<i128>(kn);
                        i128 r_signed = q_full / static_cast<i128>(A);
                        if (r_signed == 0) return true;

                        bool is_neg = (r_signed < 0);
                        u128 rem = is_neg ? static_cast<u128>(-r_signed) : static_cast<u128>(r_signed);

                        std::vector<std::pair<u32, uint16_t>> exps;
                        exps.reserve(24);
                        if (is_neg) exps.emplace_back(0, 1);
                        for (size_t q_i : q_idx) exps.emplace_back(static_cast<u32>(q_i + 1), 1);

                        int tz = ctz_u128(rem);
                        if (tz > 0) { rem >>= tz; exps.emplace_back(1, static_cast<uint16_t>(tz)); }

                        for (size_t j = 1; j < sieve_start_idx && rem > 1; ++j) {
                            u64 p = fb[j].p;
                            if (rem % p == 0) {
                                uint16_t cnt = 0;
                                do { rem /= p; ++cnt; } while (rem % p == 0);
                                if (is_in_A[j]) {
                                    for (auto &ep : exps)
                                        if (ep.first == static_cast<u32>(j + 1)) { ep.second += cnt; break; }
                                } else {
                                    exps.emplace_back(static_cast<u32>(j + 1), cnt);
                                }
                            }
                        }

                        // Divide out any extra powers of q_i in A
                        for (size_t q_i : q_idx) {
                            if (q_i < sieve_start_idx) continue;
                            u64 p = fb[q_i].p;
                            if (rem % p == 0) {
                                uint16_t cnt = 0;
                                do { rem /= p; ++cnt; } while (rem % p == 0);
                                for (auto &ep : exps)
                                    if (ep.first == static_cast<u32>(q_i + 1)) { ep.second += cnt; break; }
                            }
                        }

                        // Branchless active_j Barrett-filtered trial division with instant u64 downgrade!
                        size_t a_pos = 0;
                        const size_t a_len = active_j.size();
                        while (a_pos < a_len && (rem >> 64) != 0) {
                            size_t j = active_j[a_pos++];
                            u32 p32 = static_cast<u32>(fb[j].p);
                            u32 imod = fast_mod_u32(i, p32, fb[j].recip);
                            if (imod == static_cast<u32>(sol1[j]) || imod == static_cast<u32>(sol2[j])) {
                                uint16_t cnt = 0;
                                do { rem /= p32; ++cnt; } while (rem % p32 == 0);
                                exps.emplace_back(static_cast<u32>(j + 1), cnt);
                            }
                        }
                        if ((rem >> 64) == 0) {
                            u64 rem64 = static_cast<u64>(rem);
                            for (; a_pos < a_len && rem64 > 1; ++a_pos) {
                                size_t j = active_j[a_pos];
                                u32 p32 = static_cast<u32>(fb[j].p);
                                u32 imod = fast_mod_u32(i, p32, fb[j].recip);
                                if (imod != static_cast<u32>(sol1[j]) && imod != static_cast<u32>(sol2[j])) continue;
                                uint16_t cnt = 0;
                                do { rem64 /= p32; ++cnt; } while (rem64 % p32 == 0);
                                exps.emplace_back(static_cast<u32>(j + 1), cnt);
                            }
                            rem = rem64;
                        }

                        if (rem == 1 || rem <= lp_bound) {
                            u128 x_mod_n = (ax_plus_b >= 0)
                                               ? (static_cast<u128>(ax_plus_b) % orig_n)
                                               : ((orig_n - (static_cast<u128>(-ax_plus_b) % orig_n)) % orig_n);
                            local_batch.push_back({M.to_mont(x_mod_n), static_cast<u64>(rem), std::move(exps)});
                            if (local_batch.size() >= 16) flush_batch(local_batch);
                        }
                        return !is_stopped();
                    });
                    flush_batch(local_batch);
                }
            }
            flush_batch(local_batch);
        });
    }

    for (auto &th : threads) th.join();
    return found_factor;
}

// ============================================================================
// Mode Dispatcher
// 0: rho, 1: parallel, 2: squfof, 3: qs, 4: uber, 5: ecm, 6: mpqs, 7: siqs,
// 8: hart, 9: pm1, 10: ilp_rho, 11: ecm_s2, 12: godmode
// ============================================================================
static u128 factor_dispatch(u128 n, int mode, unsigned int num_threads) {
    if (n <= 3) return 0;
    if ((n & 1) == 0) return 2;

    static constexpr u64 small_primes[] = {3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47};
    for (u64 p : small_primes) {
        if (n % p == 0 && n > p) return p;
    }

    const int bits = bit_length_u128(n);
    const bool use64 = (n < (static_cast<u128>(1) << 63));
    const bool use_squfof = (n < (static_cast<u128>(1) << 61));

    if (mode == 0) {
        return use64 ? static_cast<u128>(brent_mont64(static_cast<u64>(n), 1, 1, nullptr))
                     : brent_mont128(n, 1, 1, nullptr);
    }
    if (mode == 2) {
        if (use_squfof) {
            u64 f = squfof_multi(static_cast<u64>(n), nullptr);
            if (f > 1 && f < n) return f;
        }
        return use64 ? static_cast<u128>(brent_mont64(static_cast<u64>(n), 1, 1, nullptr))
                     : brent_mont128(n, 1, 1, nullptr);
    }
    if (mode == 3) return cpp_quadratic_sieve(n, num_threads, nullptr);
    if (mode == 5) return cpp_ecm(n, num_threads, false, nullptr);
    if (mode == 6) return cpp_mpqs(n, num_threads, nullptr);
    if (mode == 7) return cpp_siqs(n, num_threads, nullptr);
    if (mode == 8) {
        if (n < (static_cast<u128>(1) << 56)) {
            u64 f = hart_one_line_u64(static_cast<u64>(n), 500000);
            if (f > 1 && f < n) return f;
        }
        return use64 ? static_cast<u128>(brent_mont64(static_cast<u64>(n), 1, 1, nullptr))
                     : brent_mont128(n, 1, 1, nullptr);
    }
    if (mode == 9) return cpp_pollard_pm1(n);
    if (mode == 11) return cpp_ecm(n, num_threads, true, nullptr);

    // Mode 12: GODMODE — zero thread-spawn overhead for <= 52-bit, full multi-core AVX2 SIQS + 16-stream ILP Rho above!
    if (mode == 12) {
        u128 f_fermat = quick_fermat(n, 512);
        if (f_fermat > 1 && f_fermat < n) return f_fermat;

        if (bits <= 52) {
            // Single-threaded zero-allocation fast path (~5-30 microseconds!)
            u64 f_sq = squfof_single(static_cast<u64>(n), 1, nullptr);
            if (f_sq > 1 && f_sq < n) return f_sq;
            return brent_mont64_x4(static_cast<u64>(n), 1, nullptr);
        }

        if (bits <= 62) {
            // Parallel SQUFOF + 4-way ILP 64-bit Montgomery Rho
            std::atomic<bool> found{false};
            u128 result = 0;
            auto publish = [&](u128 f) {
                if (f > 1 && f < n && !found.exchange(true, std::memory_order_acq_rel)) result = f;
            };
            std::vector<std::thread> threads;
            if (use_squfof) {
                threads.emplace_back([&]() { publish(squfof_multi(static_cast<u64>(n), &found)); });
            }
            unsigned int rt = std::max(1u, num_threads);
            for (unsigned int t = 0; t < rt; ++t) {
                threads.emplace_back([&, t]() { publish(brent_mont64_x4(static_cast<u64>(n), 1 + t * 4, &found)); });
            }
            for (auto &th : threads) th.join();
            return result;
        }

        // >= 63-bit: Full AVX2 Multi-Core SIQS + 4-Way ILP 128-bit Montgomery Rho race!
        std::atomic<bool> found{false};
        u128 result = 0;
        auto publish = [&](u128 f) {
            if (f > 1 && f < n && !found.exchange(true, std::memory_order_acq_rel)) result = f;
        };
        std::vector<std::thread> threads;
        unsigned int siqs_t = (bits >= 72) ? std::max(1u, (num_threads * 3) / 4) : std::max(1u, num_threads / 2);
        unsigned int rho_t = std::max(1u, num_threads - siqs_t);
        threads.emplace_back([&, siqs_t]() { publish(cpp_siqs(n, siqs_t, &found)); });
        for (unsigned int t = 0; t < rho_t; ++t) {
            threads.emplace_back([&, t]() { publish(brent_mont128_x4(n, 1 + t * 4, &found)); });
        }
        for (auto &th : threads) th.join();
        return result;
    }

    // Mode 1 (parallel), Mode 10 (ilp_rho), Mode 4 (uber)
    u128 f_fermat = quick_fermat(n, 2000);
    if (f_fermat > 1 && f_fermat < n) return f_fermat;

    if (mode == 10 && bits <= 50 && use64) {
        return brent_mont64_x4(static_cast<u64>(n), 1, nullptr);
    }
    if (mode == 4 && use_squfof) {
        u64 f_sq = squfof_single(static_cast<u64>(n), 1, nullptr);
        if (f_sq > 1 && f_sq < n) return f_sq;
    }

    std::atomic<bool> found{false};
    u128 result = 0;
    std::vector<std::thread> threads;
    auto publish = [&](u128 f) {
        if (f > 1 && f < n && !found.exchange(true, std::memory_order_acq_rel)) result = f;
    };

    if (mode == 4) {
        if (use_squfof) {
            threads.emplace_back([&]() { publish(squfof_multi(static_cast<u64>(n), &found)); });
        } else {
            unsigned int siqs_threads = std::max(1u, num_threads / 2);
            threads.emplace_back([&, siqs_threads]() { publish(cpp_siqs(n, siqs_threads, &found)); });
        }
    }

    unsigned int rho_threads = (mode == 4 && num_threads > 1) ? std::max(1u, num_threads / 2) : num_threads;
    const bool use_ilp = (mode == 10 || mode == 4);
    for (unsigned int t = 0; t < rho_threads; ++t) {
        threads.emplace_back([&, t, use_ilp]() {
            u128 f = 0;
            if (use_ilp) {
                f = use64 ? static_cast<u128>(brent_mont64_x4(static_cast<u64>(n), 1 + t * 4, &found))
                          : brent_mont128_x4(n, 1 + t * 4, &found);
            } else {
                f = use64 ? static_cast<u128>(brent_mont64(static_cast<u64>(n), t + 1, rho_threads, &found))
                          : brent_mont128(n, t + 1, rho_threads, &found);
            }
            publish(f);
        });
    }

    for (auto &th : threads) th.join();
    return result;
}

extern "C" int factor_cstr(const char *n_str, int mode, int threads, char *out_p, int buf_size) {
    u128 n = parse_u128(n_str);
    unsigned int tc = threads > 0 ? static_cast<unsigned int>(threads) : std::thread::hardware_concurrency();
    if (tc == 0) tc = 4;
    u128 f = factor_dispatch(n, mode, tc);
    if (f > 1 && f < n) {
        std::string s = to_string_u128(f);
        if (static_cast<int>(s.size()) + 1 <= buf_size) {
            std::memcpy(out_p, s.c_str(), s.size() + 1);
            return 1;
        }
    }
    return 0;
}

#ifndef BUILD_SHARED_LIB
int main(int argc, char **argv) {
    if (argc < 3) {
        std::cerr << "Usage: fast_factor <rho|parallel|squfof|qs|uber|ecm|mpqs|siqs|hart|pm1|ilp_rho|ecm_s2|godmode> <N> [threads]\n";
        return 2;
    }
    std::string mode_str = argv[1];
    int mode = 0;
    if (mode_str == "parallel") mode = 1;
    else if (mode_str == "squfof") mode = 2;
    else if (mode_str == "qs") mode = 3;
    else if (mode_str == "uber") mode = 4;
    else if (mode_str == "ecm") mode = 5;
    else if (mode_str == "mpqs") mode = 6;
    else if (mode_str == "siqs") mode = 7;
    else if (mode_str == "hart") mode = 8;
    else if (mode_str == "pm1") mode = 9;
    else if (mode_str == "ilp_rho") mode = 10;
    else if (mode_str == "ecm_s2") mode = 11;
    else if (mode_str == "godmode") mode = 12;

    u128 n = parse_u128(argv[2]);
    unsigned int tc = std::thread::hardware_concurrency();
    if (argc >= 4) tc = std::max(1, std::stoi(argv[3]));
    if (tc == 0) tc = 4;

    u128 f = factor_dispatch(n, mode, tc);
    if (f > 1 && f < n) {
        std::cout << to_string_u128(f) << " " << to_string_u128(n / f) << "\n";
        return 0;
    }
    return 1;
}
#endif
