#include <algorithm>
#include <atomic>
#include <bit>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <string>
#include <thread>
#include <utility>
#include <vector>

using u64 = uint64_t;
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

// Stein's Binary GCD using hardware ctz (3-5x faster than modulo GCD)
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

// 128x128 -> 256-bit full product (hi, lo)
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

// ============================================================================
// 64-bit Montgomery Arithmetic (for all odd n < 2^63)
// ============================================================================
struct Mont64 {
    u64 n;
    u64 n_inv; // -n^(-1) mod 2^64
    u64 r2;    // (2^64)^2 mod n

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

// ============================================================================
// 128-bit Montgomery Arithmetic (for all odd n < 2^126)
// ============================================================================
struct Mont128 {
    u128 n;
    u128 n_inv; // -n^(-1) mod 2^128
    u128 r2;    // (2^128)^2 mod n

    explicit Mont128(u128 mod) : n(mod) {
        u128 inv = mod;
        for (int i = 0; i < 6; ++i) inv *= static_cast<u128>(2) - mod * inv;
        n_inv = ~inv + static_cast<u128>(1);
        // Compute R mod n = (2^128) mod n = (-n) mod n
        u128 r_mod = (~mod + static_cast<u128>(1)) % mod;
        // Compute R^2 mod n via 128 doublings of r_mod (only done once per N!)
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

static u64 brent_mont64(u64 n, u64 start_c, u64 stride, std::atomic<bool> *stop_flag) {
    const Mont64 M(n);
    constexpr u64 batch_size = 256;

    for (u64 attempt = 0; attempt < 256; ++attempt) {
        if (stop_flag && stop_flag->load(std::memory_order_relaxed)) return 0;
        u64 c_raw = (start_c + attempt * stride) % n;
        if (c_raw == 0) c_raw = 1;
        u64 c = M.to_mont(c_raw);
        u64 y = M.to_mont(2 + (start_c % 97));
        u64 r = 1;
        u64 q = M.to_mont(1);
        u64 g = 1;
        u64 x = y;
        u64 ys = y;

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
        u128 q = M.to_mont(1);
        u128 g = 1;
        u128 x = y;
        u128 ys = y;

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

static u128 factor_dispatch(u128 n, bool parallel, unsigned int num_threads) {
    if (n <= 3) return 0;
    if ((n & 1) == 0) return 2;

    static constexpr u64 small_primes[] = {3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47};
    for (u64 p : small_primes) {
        if (n % p == 0 && n > p) return p;
    }

    if (parallel) {
        u128 f_fermat = quick_fermat(n, 2000);
        if (f_fermat > 1 && f_fermat < n) return f_fermat;
    }

    const bool use64 = (n < (static_cast<u128>(1) << 63));

    if (!parallel || num_threads <= 1) {
        return use64
            ? static_cast<u128>(brent_mont64(static_cast<u64>(n), 1, 1, nullptr))
            : brent_mont128(n, 1, 1, nullptr);
    }

    std::atomic<bool> found{false};
    u128 result = 0;
    std::vector<std::thread> threads;
    threads.reserve(num_threads);

    for (unsigned int t = 0; t < num_threads; ++t) {
        threads.emplace_back([&, t]() {
            u128 f = use64
                ? static_cast<u128>(brent_mont64(static_cast<u64>(n), t + 1, num_threads, &found))
                : brent_mont128(n, t + 1, num_threads, &found);
            if (f > 1 && f < n) {
                if (!found.exchange(true, std::memory_order_acq_rel)) {
                    result = f;
                }
            }
        });
    }

    for (auto &th : threads) th.join();
    return result;
}

// C ABI entry point for zero-overhead Python ctypes calls
extern "C" int factor_cstr(const char *n_str, int parallel, int threads, char *out_p, int buf_size) {
    u128 n = parse_u128(n_str);
    unsigned int tc = threads > 0 ? static_cast<unsigned int>(threads) : std::thread::hardware_concurrency();
    if (tc == 0) tc = 4;
    u128 f = factor_dispatch(n, parallel != 0, tc);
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
        std::cerr << "Usage: fast_factor <rho|parallel> <N> [threads]\n";
        return 2;
    }
    std::string mode = argv[1];
    u128 n = parse_u128(argv[2]);
    unsigned int tc = std::thread::hardware_concurrency();
    if (argc >= 4) tc = std::max(1, std::stoi(argv[3]));
    if (tc == 0) tc = 4;

    u128 f = factor_dispatch(n, mode == "parallel", tc);
    if (f > 1 && f < n) {
        std::cout << to_string_u128(f) << " " << to_string_u128(n / f) << "\n";
        return 0;
    }
    return 1;
}
#endif
