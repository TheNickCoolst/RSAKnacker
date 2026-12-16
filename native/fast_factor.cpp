#include <algorithm>
#include <atomic>
#include <cstdint>
#include <iostream>
#include <string>
#include <thread>
#include <vector>

using u64 = uint64_t;
using u128 = unsigned __int128;

static u128 parse_u128(const std::string &s) {
    u128 val = 0;
    for (char ch : s) {
        if (ch >= '0' && ch <= '9') {
            val = val * 10 + static_cast<u128>(ch - '0');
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

static u128 gcd_u128(u128 a, u128 b) {
    while (b != 0) {
        u128 t = a % b;
        a = b;
        b = t;
    }
    return a;
}

static inline u128 mulmod_u128(u128 a, u128 b, u128 mod) {
    if (mod <= (static_cast<u128>(1) << 63)) {
        return (a * b) % mod;
    }
    u128 res = 0;
    a %= mod;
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

static inline u128 abs_diff(u128 a, u128 b) {
    return a >= b ? (a - b) : (b - a);
}

static u128 isqrt_u128(u128 n) {
    if (n == 0) return 0;
    u128 x = static_cast<u128>(1) << ((128 - __builtin_clzll(static_cast<u64>(n >> 64 ? n >> 64 : n))) / 2);
    if (n >> 64) {
        int bits = 128 - __builtin_clzll(static_cast<u64>(n >> 64));
        x = static_cast<u128>(1) << ((bits + 1) / 2);
    } else {
        int bits = 64 - __builtin_clzll(static_cast<u64>(n));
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

static u128 brent_rho_worker(u128 n, u64 start_c, u64 stride, std::atomic<bool> *stop_flag) {
    constexpr int batch_size = 128;
    for (u64 attempt = 0; attempt < 256; ++attempt) {
        if (stop_flag && stop_flag->load(std::memory_order_relaxed)) {
            return 0;
        }
        u128 c = static_cast<u128>(start_c + attempt * stride) % n;
        if (c == 0) c = 1;

        u128 y = 2 + (start_c % 97);
        u128 r = 1;
        u128 q = 1;
        u128 g = 1;
        u128 x = y;
        u128 ys = y;

        while (g == 1) {
            if (stop_flag && stop_flag->load(std::memory_order_relaxed)) {
                return 0;
            }
            x = y;
            for (u128 i = 0; i < r; ++i) {
                y = mulmod_u128(y, y, n) + c;
                if (y >= n) y -= n;
            }
            u128 k = 0;
            while (k < r && g == 1) {
                if (stop_flag && stop_flag->load(std::memory_order_relaxed)) {
                    return 0;
                }
                ys = y;
                u128 steps = std::min<u128>(batch_size, r - k);
                for (u128 i = 0; i < steps; ++i) {
                    y = mulmod_u128(y, y, n) + c;
                    if (y >= n) y -= n;
                    q = mulmod_u128(q, abs_diff(x, y), n);
                }
                g = gcd_u128(q, n);
                k += steps;
            }
            r <<= 1;
        }

        if (g == n) {
            g = 1;
            while (g == 1) {
                ys = mulmod_u128(ys, ys, n) + c;
                if (ys >= n) ys -= n;
                g = gcd_u128(abs_diff(x, ys), n);
            }
        }

        if (g > 1 && g < n) {
            return g;
        }
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 3) {
        std::cerr << "Usage: fast_factor <rho|parallel> <N> [threads]\n";
        return 2;
    }

    std::string mode = argv[1];
    u128 n = parse_u128(argv[2]);
    if (n <= 3) return 1;
    if ((n & 1) == 0) {
        std::cout << "2 " << to_string_u128(n >> 1) << "\n";
        return 0;
    }

    // Small prime check
    static constexpr u64 small_primes[] = {3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47};
    for (u64 p : small_primes) {
        if (n % p == 0 && n > p) {
            std::cout << p << " " << to_string_u128(n / p) << "\n";
            return 0;
        }
    }

    if (mode == "rho") {
        u128 f = brent_rho_worker(n, 1, 1, nullptr);
        if (f > 1 && f < n) {
            std::cout << to_string_u128(f) << " " << to_string_u128(n / f) << "\n";
            return 0;
        }
        return 1;
    }

    if (mode == "parallel") {
        // Quick Fermat probe first to catch close primes instantly
        u128 f_fermat = quick_fermat(n, 2000);
        if (f_fermat > 1 && f_fermat < n) {
            std::cout << to_string_u128(f_fermat) << " " << to_string_u128(n / f_fermat) << "\n";
            return 0;
        }

        unsigned int num_threads = std::thread::hardware_concurrency();
        if (argc >= 4) {
            num_threads = std::max(1, std::stoi(argv[3]));
        }
        if (num_threads == 0) num_threads = 4;

        std::atomic<bool> found{false};
        u128 result = 0;
        std::vector<std::thread> threads;
        threads.reserve(num_threads);

        for (unsigned int t = 0; t < num_threads; ++t) {
            threads.emplace_back([&, t]() {
                u128 f = brent_rho_worker(n, t + 1, num_threads, &found);
                if (f > 1 && f < n) {
                    if (!found.exchange(true, std::memory_order_acq_rel)) {
                        result = f;
                    }
                }
            });
        }

        for (auto &th : threads) {
            th.join();
        }

        if (result > 1 && result < n) {
            std::cout << to_string_u128(result) << " " << to_string_u128(n / result) << "\n";
            return 0;
        }
        return 1;
    }

    return 2;
}
