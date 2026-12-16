#include <algorithm>
#include <atomic>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
#include <string>
#include <thread>
#include <utility>
#include <vector>

using u64 = uint64_t;
using i64 = int64_t;
using u128 = unsigned __int128;

static u128 parse_u128(const char *s) {
    u128 val = 0;
    for (; *s; ++s) {
        if (*s >= '0' && *s <= '9') {
            val = val * 10 + static_cast<u128>(*s - '0');
        }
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
    u64 a_lo = static_cast<u64>(a);
    u64 a_hi = static_cast<u64>(a >> 64);
    u64 b_lo = static_cast<u64>(b);
    u64 b_hi = static_cast<u64>(b >> 64);

    u128 p0 = static_cast<u128>(a_lo) * b_lo;
    u128 p1 = static_cast<u128>(a_lo) * b_hi;
    u128 p2 = static_cast<u128>(a_hi) * b_lo;
    u128 p3 = static_cast<u128>(a_hi) * b_hi;

    u128 mid = (p0 >> 64) + static_cast<u64>(p1) + static_cast<u64>(p2);
    u128 lo = (p0 & 0xFFFFFFFFFFFFFFFFULL) | (mid << 64);
    u128 hi = p3 + (p1 >> 64) + (p2 >> 64) + (mid >> 64);
    return {hi, lo};
}

static inline u128 mulmod_u128(u128 a, u128 b, u128 mod) {
    if (mod <= (static_cast<u128>(1) << 63)) {
        return ((a % mod) * (b % mod)) % mod;
    }
    u128 res = 0;
    a %= mod;
    b %= mod;
    while (b > 0) {
        if (b & 1) {
            res += a;
            if (res >= mod) res -= mod;
        }
        a <<= 1;
        if (a >= mod) a -= mod;
        b >>= 1;
    }
    return res;
}

static inline u128 powmod_u128(u128 base, u64 exp, u128 mod) {
    u128 res = 1;
    base %= mod;
    while (exp > 0) {
        if (exp & 1) res = mulmod_u128(res, base, mod);
        base = mulmod_u128(base, base, mod);
        exp >>= 1;
    }
    return res;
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

static inline u64 isqrt_u64(u64 n) {
    if (n == 0) return 0;
    u64 x = static_cast<u64>(std::sqrt(static_cast<double>(n)));
    while ((static_cast<u128>(x) + 1) * (static_cast<u128>(x) + 1) <= n) ++x;
    while (static_cast<u128>(x) * x > n) --x;
    return x;
}

static u128 isqrt_u128(u128 n) {
    if (n == 0) return 0;
    u128 x;
    if (n >> 64) {
        int bits = 128 - std::countl_zero(static_cast<u64>(n >> 64));
        x = static_cast<u128>(1) << ((bits + 1) / 2);
    } else {
        int bits = 64 - std::countl_zero(static_cast<u64>(n));
        x = static_cast<u128>(1) << ((bits + 1) / 2);
    }
    while (true) {
        u128 y = (x + n / x) >> 1;
        if (y >= x) return x;
        x = y;
    }
}

// ============================================================================
// 64-bit & 128-bit Montgomery Arithmetic
// ============================================================================
struct Mont64 {
    u64 n, n_inv, r2;

    explicit Mont64(u64 mod) : n(mod) {
        u64 inv = mod;
        for (int i = 0; i < 5; ++i) inv *= 2ULL - mod * inv;
        n_inv = ~inv + 1ULL;
        u64 r_mod = static_cast<u64>((static_cast<u128>(1) << 64) % mod);
        r2 = static_cast<u64>((static_cast<u128>(r_mod) * r_mod) % mod);
    }

    inline u64 redc(u128 t) const {
        u64 m = static_cast<u64>(t) * n_inv;
        u64 u = static_cast<u64>((t + static_cast<u128>(m) * n) >> 64);
        return u >= n ? u - n : u;
    }

    inline u64 mul(u64 a, u64 b) const { return redc(static_cast<u128>(a) * b); }
    inline u64 to_mont(u64 x) const { return mul(x % n, r2); }
};

struct Mont128 {
    u128 n, n_inv, r2;

    explicit Mont128(u128 mod) : n(mod) {
        u128 inv = mod;
        for (int i = 0; i < 6; ++i) inv *= static_cast<u128>(2) - mod * inv;
        n_inv = ~inv + static_cast<u128>(1);
        u128 r_mod = (~mod + static_cast<u128>(1)) % mod;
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

    inline u128 mul(u128 a, u128 b) const {
        auto [hi, lo] = mul128(a, b);
        return redc(hi, lo);
    }

    inline u128 to_mont(u128 x) const { return mul(x % n, r2); }
};

static u128 quick_fermat(u128 n, int max_steps) {
    u128 a = isqrt_u128(n);
    if (a * a == n) return a;
    a += 1;
    u128 b2 = a * a - n;
    for (int i = 0; i < max_steps; ++i) {
        u128 b = isqrt_u128(b2);
        if (b * b == b2) {
            u128 p = a - b;
            if (p > 1 && p < n) return p;
            return 0;
        }
        b2 += (a << 1) + 1;
        a += 1;
    }
    return 0;
}

// ============================================================================
// Shanks' SQUFOF (32-bit L1-cache arithmetic for n < 2^62)
// ============================================================================
static u64 squfof_single(u64 n, u64 k, std::atomic<bool> *stop_flag) {
    if (n > std::numeric_limits<u64>::max() / k) return 0;
    u64 kn = k * n;
    u64 s = isqrt_u64(kn);
    if (s * s == kn) {
        u64 g = gcd_u64(s, n);
        return (g > 1 && g < n) ? g : 0;
    }

    u64 P0 = s;
    u64 Q0 = 1;
    u64 Q1 = kn - s * s;
    if (Q1 == 0) return 0;

    constexpr u64 max_iter = 1000000;
    for (u64 i = 1; i <= max_iter; ++i) {
        if ((i & 4095) == 0 && stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;

        u64 b = (s + P0) / Q1;
        u64 P1 = b * Q1 - P0;
        u64 Q2 = Q0 + b * (P0 - P1);

        if ((i & 1) == 0) {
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
                        Pr = Pr_next;
                        Qr0 = Qr1;
                        Qr1 = Qr2;
                    }
                }
            }
        }

        P0 = P1;
        Q0 = Q1;
        Q1 = Q2;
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
// Montgomery Brent Pollard-Rho (64-bit & 128-bit)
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
        u64 r = 1, q = M.to_mont(1), g = 1, x = y, ys = y;

        while (g == 1) {
            if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
            x = y;
            for (u64 i = 0; i < r; ++i) {
                y = M.mul(y, y) + c;
                if (y >= n) y -= n;
            }
            u64 k = 0;
            while (k < r && g == 1) {
                if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
                ys = y;
                u64 steps = std::min<u64>(batch_size, r - k);
                for (u64 i = 0; i < steps; ++i) {
                    y = M.mul(y, y) + c;
                    if (y >= n) y -= n;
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
                ys = M.mul(ys, ys) + c;
                if (ys >= n) ys -= n;
                g = gcd_u64(abs_diff_u64(x, ys), n);
            }
        }
        if (g > 1 && g < n) return g;
    }
    return 0;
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
        u128 q = M.to_mont(1), g = 1, x = y, ys = y;

        while (g == 1) {
            if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
            x = y;
            for (u64 i = 0; i < r; ++i) {
                y = M.mul(y, y) + c;
                if (y >= n) y -= n;
            }
            u64 k = 0;
            while (k < r && g == 1) {
                if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
                ys = y;
                u64 steps = std::min<u64>(batch_size, r - k);
                for (u64 i = 0; i < steps; ++i) {
                    y = M.mul(y, y) + c;
                    if (y >= n) y -= n;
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
                ys = M.mul(ys, ys) + c;
                if (ys >= n) ys -= n;
                g = gcd_u128(abs_diff_u128(x, ys), n);
            }
        }
        if (g > 1 && g < n) return g;
    }
    return 0;
}

// ============================================================================
// Native C++20 Quadratic Sieve (L1-Cache uint8_t Sieve + Word-Packed GF(2))
// ============================================================================
static u64 tonelli_shanks_u64(u64 n_mod_p, u64 p) {
    if (n_mod_p == 0) return 0;
    if (powmod_u64(n_mod_p, (p - 1) >> 1, p) != 1) return UINT64_MAX;
    if ((p & 3) == 3) return powmod_u64(n_mod_p, (p + 1) >> 2, p);

    u64 q = p - 1;
    int s = 0;
    while ((q & 1) == 0) {
        q >>= 1;
        ++s;
    }
    u64 z = 2;
    while (powmod_u64(z, (p - 1) >> 1, p) != p - 1) ++z;

    int m = s;
    u64 c = powmod_u64(z, q, p);
    u64 t = powmod_u64(n_mod_p, q, p);
    u64 r = powmod_u64(n_mod_p, (q + 1) >> 1, p);

    while (t != 1) {
        int i = 1;
        u64 t2 = static_cast<u64>((static_cast<u128>(t) * t) % p);
        while (t2 != 1) {
            t2 = static_cast<u64>((static_cast<u128>(t2) * t2) % p);
            ++i;
        }
        u64 b = powmod_u64(c, 1ULL << (m - i - 1), p);
        m = i;
        c = static_cast<u64>((static_cast<u128>(b) * b) % p);
        t = static_cast<u64>((static_cast<u128>(t) * c) % p);
        r = static_cast<u64>((static_cast<u128>(r) * b) % p);
    }
    return r;
}

static u128 cpp_quadratic_sieve(u128 n, std::atomic<bool> *stop_flag) {
    u128 root = isqrt_u128(n);
    if (root * root == n) return root;

    double ln_n = std::log(static_cast<double>(n));
    double ln_ln_n = std::max(1.0, std::log(std::max(ln_n, 2.0)));
    double L = std::exp(std::sqrt(ln_n * ln_ln_n));
    int bound = std::clamp(static_cast<int>(std::pow(L, 0.70710678) * 0.85), 80, 30000);

    // Sieve small primes up to bound
    std::vector<uint8_t> is_prime(bound + 1, 1);
    is_prime[0] = is_prime[1] = 0;
    for (int p = 2; p * p <= bound; ++p) {
        if (is_prime[p]) {
            for (int m = p * p; m <= bound; m += p) is_prime[m] = 0;
        }
    }

    struct FBPrime {
        u64 p;
        u64 r1;
        u64 r2; // UINT64_MAX if only 1 root
        uint8_t log4;
    };
    std::vector<FBPrime> fb;
    fb.reserve(bound / 6);

    for (int p = 2; p <= bound; ++p) {
        if (!is_prime[p]) continue;
        u64 rem = static_cast<u64>(n % static_cast<u64>(p));
        if (rem == 0 && static_cast<u128>(p) < n) return static_cast<u128>(p);
        if (p == 2) {
            fb.push_back({2, 1, UINT64_MAX, 4});
        } else {
            u64 r = tonelli_shanks_u64(rem, static_cast<u64>(p));
            if (r != UINT64_MAX) {
                uint8_t l4 = static_cast<uint8_t>(std::max(1.0, std::round(std::log2(static_cast<double>(p)) * 4.0)));
                fb.push_back({static_cast<u64>(p), r, (r == 0 ? UINT64_MAX : static_cast<u64>(p) - r), l4});
            }
        }
    }

    const size_t fb_len = fb.size();
    if (fb_len == 0) return 0;
    const size_t p_words = (fb_len + 63) / 64;

    struct Relation {
        u128 x_mod_n;
        std::vector<std::pair<uint32_t, uint16_t>> exps;
    };
    std::vector<Relation> relations;
    relations.reserve(fb_len + 64);

    // Incremental GF(2) pivots
    std::vector<int> pivot_row(fb_len, -1);
    std::vector<std::vector<u64>> basis_parity;
    std::vector<std::vector<u64>> basis_comb;

    constexpr size_t BLOCK_SIZE = 32768; // Fits in L1 CPU cache!
    std::vector<uint8_t> sieve(BLOCK_SIZE);
    const double tol_log4 = std::max(48.0, std::log2(static_cast<double>(bound)) * 6.5);

    u64 start = 1;
    for (int block = 0; block < 4000; ++block) {
        if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;

        std::fill(sieve.begin(), sieve.end(), 0);
        for (const auto &fp : fb) {
            u64 base_mod = static_cast<u64>((root + start) % fp.p);
            u64 off1 = (fp.r1 >= base_mod) ? (fp.r1 - base_mod) : (fp.r1 + fp.p - base_mod);
            for (size_t i = off1; i < BLOCK_SIZE; i += fp.p) {
                uint16_t v = sieve[i] + fp.log4;
                sieve[i] = v > 255 ? 255 : static_cast<uint8_t>(v);
            }
            if (fp.r2 != UINT64_MAX && fp.r2 != fp.r1) {
                u64 off2 = (fp.r2 >= base_mod) ? (fp.r2 - base_mod) : (fp.r2 + fp.p - base_mod);
                for (size_t i = off2; i < BLOCK_SIZE; i += fp.p) {
                    uint16_t v = sieve[i] + fp.log4;
                    sieve[i] = v > 255 ? 255 : static_cast<uint8_t>(v);
                }
            }
        }

        u128 mid_x = root + start + (BLOCK_SIZE >> 1);
        u128 mid_q = mid_x * mid_x - n;
        double target = std::log2(std::max(static_cast<double>(mid_q), 2.0)) * 4.0 - tol_log4;
        uint8_t thresh = target <= 0 ? 0 : (target >= 255 ? 255 : static_cast<uint8_t>(target));

        for (size_t i = 0; i < BLOCK_SIZE; ++i) {
            if (sieve[i] < thresh) continue;

            u128 x_val = root + start + i;
            u128 q_val = x_val * x_val - n;
            if (q_val == 0) continue;

            u128 rem = q_val;
            std::vector<std::pair<uint32_t, uint16_t>> exps;
            std::vector<u64> parity(p_words, 0);

            for (uint32_t j = 0; j < fb_len; ++j) {
                u64 p = fb[j].p;
                if (rem % p == 0) {
                    uint16_t cnt = 0;
                    do {
                        rem /= p;
                        ++cnt;
                    } while (rem % p == 0);
                    exps.emplace_back(j, cnt);
                    if (cnt & 1) parity[j >> 6] |= (1ULL << (j & 63));
                    if (rem == 1) break;
                }
            }
            if (rem != 1) continue;

            const size_t rel_idx = relations.size();
            relations.push_back({x_val % n, std::move(exps)});

            const size_t c_words = (rel_idx + 64) / 64;
            std::vector<u64> comb(c_words, 0);
            comb[rel_idx >> 6] |= (1ULL << (rel_idx & 63));

            // Reduce parity against existing GF(2) pivots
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
                // Found a null-space dependency -> extract factor!
                u128 x_prod = 1;
                std::vector<uint32_t> total_exp(fb_len, 0);
                for (size_t cw = 0; cw < comb.size(); ++cw) {
                    u64 mask = comb[cw];
                    while (mask) {
                        int b = std::countr_zero(mask);
                        size_t r_idx = (cw << 6) + static_cast<size_t>(b);
                        x_prod = mulmod_u128(x_prod, relations[r_idx].x_mod_n, n);
                        for (const auto &[fb_i, cnt] : relations[r_idx].exps) {
                            total_exp[fb_i] += cnt;
                        }
                        mask &= mask - 1;
                    }
                }

                u128 y_prod = 1;
                for (size_t j = 0; j < fb_len; ++j) {
                    if (total_exp[j] >= 2) {
                        y_prod = mulmod_u128(y_prod, powmod_u128(fb[j].p, total_exp[j] >> 1, n), n);
                    }
                }

                u128 g1 = gcd_u128(abs_diff_u128(x_prod, y_prod), n);
                if (g1 > 1 && g1 < n) return g1;
                u128 g2 = gcd_u128((x_prod + y_prod) % n, n);
                if (g2 > 1 && g2 < n) return g2;
            }
        }
        start += BLOCK_SIZE;
    }
    return 0;
}

// ============================================================================
// Mode Dispatcher
// mode 0: rho (single-threaded Montgomery Brent-Rho)
// mode 1: parallel (multi-core Montgomery Brent-Rho + Fermat)
// mode 2: squfof (Shanks SQUFOF for n < 2^62, fallback to Mont64)
// mode 3: qs (Native C++20 Quadratic Sieve)
// mode 4: uber (Multi-Core Race: Fermat + SQUFOF/QS + Montgomery Rho!)
// ============================================================================
static u128 factor_dispatch(u128 n, int mode, unsigned int num_threads) {
    if (n <= 3) return 0;
    if ((n & 1) == 0) return 2;

    static constexpr u64 small_primes[] = {3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47};
    for (u64 p : small_primes) {
        if (n % p == 0 && n > p) return p;
    }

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

    if (mode == 3) {
        return cpp_quadratic_sieve(n, nullptr);
    }

    // Mode 1 (parallel rho) or Mode 4 (uber hybrid race)
    u128 f_fermat = quick_fermat(n, 2000);
    if (f_fermat > 1 && f_fermat < n) return f_fermat;

    if (mode == 4 && use_squfof) {
        // Fast SQUFOF first for <= 60-bit (often finishes in < 50 microseconds!)
        u64 f_sq = squfof_single(static_cast<u64>(n), 1, nullptr);
        if (f_sq > 1 && f_sq < n) return f_sq;
    }

    std::atomic<bool> found{false};
    u128 result = 0;
    std::vector<std::thread> threads;
    threads.reserve(num_threads + 1);

    auto publish = [&](u128 f) {
        if (f > 1 && f < n) {
            if (!found.exchange(true, std::memory_order_acq_rel)) {
                result = f;
            }
        }
    };

    if (mode == 4) {
        // Dedicated thread running Quadratic Sieve (or Multi-Multiplier SQUFOF for < 61-bit)
        threads.emplace_back([&]() {
            u128 f = use_squfof ? static_cast<u128>(squfof_multi(static_cast<u64>(n), &found))
                                : cpp_quadratic_sieve(n, &found);
            publish(f);
        });
    }

    unsigned int rho_threads = (mode == 4 && num_threads > 1) ? (num_threads - 1) : num_threads;
    for (unsigned int t = 0; t < rho_threads; ++t) {
        threads.emplace_back([&, t]() {
            u128 f = use64
                ? static_cast<u128>(brent_mont64(static_cast<u64>(n), t + 1, rho_threads, &found))
                : brent_mont128(n, t + 1, rho_threads, &found);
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
        std::cerr << "Usage: fast_factor <rho|parallel|squfof|qs|uber> <N> [threads]\n";
        return 2;
    }
    std::string mode_str = argv[1];
    int mode = 0;
    if (mode_str == "parallel") mode = 1;
    else if (mode_str == "squfof") mode = 2;
    else if (mode_str == "qs") mode = 3;
    else if (mode_str == "uber") mode = 4;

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
