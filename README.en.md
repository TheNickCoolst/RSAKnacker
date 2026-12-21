# 🔐 RSAKnacker — High-Performance RSA Factorization & Research Lab

A modular **Python + C++20 (64/128/256-Bit CIOS Montgomery)** benchmark and experiment lab. It uses **GitHub Actions** to measure reproducibly how long current RSA factorization algorithms take — and lets **your own new ideas** compete directly on the leaderboard.

German version: [README.md](README.md)

## ⚡ 21 Algorithms (Baselines + Native C++20 Ideas up to 250 Bit)

| Algorithm | Type | Language | Highlight |
|---|---|---|---|
| `trial_division` | 📏 Baseline | Python | Wheel-510510 trial division up to √n |
| `fermat` | 📏 Baseline | Python | Close primes (`close_primes`) |
| `pollard_rho` | 📏 Baseline | Python | Brent Rho + batch GCD |
| `pollard_p1` | 📏 Baseline | Python | Smooth `p - 1` |
| `williams_p1` | 📏 Baseline | Python | Lucas sequences for smooth `p + 1` |
| `ecm` | 📏 Baseline | Python | Lenstra elliptic curve method (stages 1+2) |
| `quadratic_sieve` | 📏 Baseline | Python | Subexponential sieve (GF(2) bitmasks) |
| `cpp_pollard_rho` | 📏 Baseline | **C++20** | 64/128/256-bit CIOS Montgomery Brent Rho (`ctypes`) |
| `idea_hybrid_v1` | 🧪 Idea | Python | Adaptive portfolio (Wheel → Fermat → p-1 → 256-batch Rho) |
| `idea_fermat_lehman` | 🧪 Idea | Python | Lehman factorization: Fermat search with multipliers k up to ∛n |
| `idea_cpp_trial_division` | 🧪 Idea | **C++20** | Simple trial division up to √n (Idea, explicitly not a baseline) |
| `idea_cpp_parallel_rho` | 🧪 Idea | **C++20** | Multi-core Montgomery Rho + 99.2% bitmask Fermat |
| `idea_cpp_ilp_rho` | 🧪 Idea | **C++20** | **4-way superscalar ILP** (16 parallel streams across all cores) |
| `idea_cpp_squfof` | 🧪 Idea | **C++20** | Shanks SQUFOF (32-bit L1 cache + QR bitmask filter) |
| `idea_cpp_hart` | 🧪 Idea | **C++20** | William Hart's one-line factorizer (99.2% QR filter) |
| `idea_cpp_pm1` | 🧪 Idea | **C++20** | 64/128/256-bit CIOS Montgomery `p - 1` (up to 250 bit!) |
| `idea_cpp_ecm` | 🧪 Idea | **C++20** | Multi-core 64/128/256-bit CIOS Montgomery ECM |
| `idea_cpp_qs` | 🧪 Idea | **C++20** | Multi-core 1-LP single-poly QS + SWAR `0x80` scanner |
| `idea_cpp_mpqs` | 🧪 Idea | **C++20** | Multi-core 1-LP MPQS + Knuth-Schroeppel + SWAR `0x80` |
| `idea_cpp_siqs` | 🧪 Idea | **C++20** | **True SIQS** (Gray-code `O(1)` switch + Barrett trial division + batching) |
| `idea_cpp_uber_hybrid` | 🧪 Idea | **C++20** | **Multi-core race** (Fermat + SQUFOF + SIQS + 4-way ILP Rho + Mont256 ECM) |

## 🚀 Run the Benchmark on GitHub Actions

1. Open **Actions** → **RSA Factorization Benchmark** → **Run workflow**.
2. Choose a preset (`quick`, `standard`, `extreme`, `demo-2048`) or custom `bits` (e.g. `48,64,72,80,88,96,128,144`), a profile (`balanced`, `close_primes`, `smooth`, `unbalanced`, `all`) and a timeout.
3. The results (🏆 leaderboard, 📊 tables, 📈 Mermaid chart & 🔮 RSA-2048 extrapolation) appear directly in the **GitHub Actions Job Summary**.

The test job runs on pull requests and on push to `main` with Python `3.12` and `3.13`. Both jobs use the pip cache (`cache: "pip"`) and minimal permissions (`contents: read`). The manually selectable input `preset` supports `quick`, `standard`, `extreme` and `demo-2048`; custom `bits` take precedence.

The workflow stores the built native library (`native/libfast_factor.so` and `native/fast_factor`) as an artifact (`native-library-py3.12`/`py3.13` in the test matrix, `native-library` in the benchmark job).

On pull requests the extra job `benchmark diff` also runs. It measures the quick preset on `main` (baseline) and on the PR, compares both runs with `benchmarks.benchmark_diff` and publishes the diff table in the Job Summary. On PRs from the same repository it writes the result as a comment on the PR; on foreign forks it skips the comment because the token has no write access there. A warning (`::warning::`) appears when a case is at least 2× slower than the baseline (from 0.005 s baseline median) or its status gets worse. The warning does not block the merge; PR permissions stay limited to `contents: read` plus `pull-requests: write` in the diff job.

### Run the 2048-Bit Lab Test Locally

```bash
python3 -m benchmarks.runner --demo-2048 --samples 3 --repeat 10
```

With `--repeat 10` Python starts once and tests the same three numbers ten times. Each of the 30 measurements is stored with `run_index` and `sample_index` in `results/latest.json`. Without `--repeat` the demo runs once locally. In GitHub Actions ten runs are preset for `demo-2048`.

For several test series in a row Python stays open with this option. With `python3 -m pip install -r requirements.txt` you get the faster JSON encoder `orjson` in the pinned version under CPython. Without it the demo uses the standard library.

```bash
python3 -m benchmarks.runner --demo-2048 --repeat 10 --interactive
```

The first series starts immediately. With **Enter** you recompute and recheck all 30 results. With **q** and **Enter** you end the session. **Ctrl+C** ends the wait loop cleanly and stops the worker process. The session prepares the test numbers once. Each series replaces both reports and shows the summary plus possible errors in the terminal. The series time covers computation, checking and reports. The one-time preparation is reported separately. The wait time for input is not counted.

Each test number is the product of two deliberately close 1024-bit primes. For the standard seed 42 and up to three examples the runner loads the products from `benchmarks/demo_2048.txt`. With a different seed or more examples it generates the whole series anew. Fermat computes the factors on every run. On macOS and Linux the stored examples run directly in the main process with free `SIGALRM`. Otherwise the runner uses its own worker process. The runner starts this process once and reuses it for all examples. After a timeout or crash it starts a new process. The time limit applies per example in both cases. The runner checks the result and logs preparation and factorization separately in `results/latest.json` and `results/summary.md`. The measurements apply only to these artificial examples and cannot be transferred to regular RSA-2048 keys.

## 🛠️ Run Locally

Short benchmark run with a preset:

```bash
python3 -m benchmarks.runner --preset quick --algorithms all --profile balanced --timeout 12 --samples 3 --output-dir results
```

Or with custom bit sizes:

```bash
python3 -m benchmarks.runner --bits "32,40,48,56" --algorithms all --profile balanced --timeout 12 --samples 3 --output-dir results
```

Dependencies and tests:

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
```

`requirements.txt` contains only the runtime dependency `orjson` (pinned exactly). `requirements-dev.txt` adds `pytest`, `ruff` and `mypy` in pinned versions.

Tests, lint, type check, benchmark and Slop Guard via the Makefile:

```bash
make install-dev
make test
make format
make lint
make typecheck
make bench
make guard
make hooks
```

### Lint, Type Check and Local Pre-Commit Hook

The rules are in `pyproject.toml`:

```bash
python3 -m ruff format .
python3 -m ruff check .
python3 -m ruff format --check .
python3 -m mypy
```

- `make format` formats all Python files with `ruff format`. `make lint` additionally checks with `ruff format --check .` whether the formatting is followed; CI does the same check.
- `ruff` checks `E`, `F`, `I`, `UP`, `B`, `SIM`, `C4` and `RUF`. Line length (`E501`) and German typography (`RUF001`–`RUF003`) are deliberately excluded; `algorithms/__init__.py` may trigger `E402` because of import-time measurement.
- `mypy` checks `algorithms/`, `benchmarks/`, `tests/` and `.github/scripts/slop_guard.py` with `check_untyped_defs`, `warn_unused_ignores` and `no_implicit_optional`. The optional library `orjson` has no stub file; it is registered as an optional module in `pyproject.toml`.

The local pre-commit hook installs and starts the Slop Guard before every commit:

```bash
make hooks
```

The script `scripts/install_hooks.sh` creates `.git/hooks/pre-commit`. The hook checks all changes against `HEAD` with `.github/scripts/slop_guard.py --base HEAD` and blocks commits on Slop Guard errors. To remove it, delete `.git/hooks/pre-commit`.

Compare two benchmark JSON runs locally (speedup, delta and status changes):

```bash
python3 -m benchmarks.compare_runs results/old/latest.json results/latest.json
python3 -m benchmarks.compare_runs results/old/latest.json results/latest.json --json
```

Rebuild the native library (macOS/Linux, g++):

```bash
g++ -O3 -march=native -flto -funroll-loops -pthread -std=c++20 -shared -fPIC -DBUILD_SHARED_LIB native/fast_factor.cpp -o native/libfast_factor.so
```

Slop Guard for the diff against HEAD:

```bash
python3 .github/scripts/slop_guard.py --base HEAD
```

### Slop Guard Rules

The guard checks changed lines, explicit files or all files. Errors abort with exit code 1, warnings do not.

- Errors: merge conflict markers, possible secrets, debug code, bare `except:`, swallowed `except ...: pass`, `eval`/`exec`/`__import__` and unsafe workflow settings.
- Warnings: `console.log`/`console.debug`, `TODO`/`FIXME`/`XXX` and Python functions over 150 lines (`long-function`).
- Existing exceptions for long functions: `build_markdown_report` in `benchmarks/reporting.py` and `main` in `benchmarks/runner.py`.
- `# slop-ignore` suppresses a finding on that line; for functions it stands in the `def` line.
- `--json` outputs structured JSON with `schema_version`, `ok`, `errors`, `warnings` and `findings`. On errors the exit code stays 1.

### Architecture Overview

```mermaid
flowchart LR
    CLI["benchmarks/runner.py<br/>CLI + flow"] --> Dataset["benchmarks/dataset.py<br/>test cases + cache"]
    CLI --> Worker["benchmarks/worker.py<br/>isolated worker"]
    Worker --> Algos["algorithms/<br/>Python + C++20"]
    Algos --> Native["native/fast_factor.cpp<br/>via ctypes"]
    CLI --> Reporting["benchmarks/reporting.py<br/>report + CSV"]
    Reporting --> Status["benchmarks/status.py"]
    CLI --> Results["results/<br/>latest.json + summary.md"]
    Compare["benchmarks/compare_runs.py"] --> Results
    Guard[".github/scripts/slop_guard.py"] --> CI[".github/workflows/"]
```

- `algorithms/base.py`: interface `Factorizer`, `verify_factors` and category `baseline`/`idea`.
- `algorithms/__init__.py`: registry `ALGORITHMS` and selection via `get_algorithms`.
- `algorithms/*.py`: Python baselines and ideas; `cpp_factorizers.py` binds the C++20 modes from `native/fast_factor.cpp` via `ctypes`.
- `benchmarks/dataset.py`: deterministic test case generation, Miller-Rabin test and JSON cache.
- `benchmarks/runner.py`: CLI, flow control, isolated worker process with queue and restart; re-exports the old symbols for tests.
- `benchmarks/worker.py`: worker loop, time limits, demo timer, measurement and error formatting.
- `benchmarks/log.py`: logging setup (`--quiet`/`--verbose`), info output on `stdout`, warnings and errors on `stderr`.
- `benchmarks/reporting.py`: statistics, formatting, CSV/JSON helpers, color output and Markdown report.
- `benchmarks/benchmark_diff.py`: diff against a baseline and regression warnings for PR comments.
- `benchmarks/status.py`: shared status constants (`ok`, `timeout`, `failed`, `error`).
- `benchmarks/compare_runs.py`: comparison of two benchmark JSON runs with speedup and status diff.
- `tests/`: unit and property tests; `tests/conftest.py` contains shared fixtures.
- `Makefile`: targets `install`, `install-dev`, `test`, `format`, `lint`, `typecheck`, `bench`, `guard` and `hooks` for local flows.
- `pyproject.toml`: rules for `ruff` and `mypy`.
- `scripts/install_hooks.sh`: installs the local Slop Guard pre-commit hook.
- `.github/workflows/`: minimally permitted workflows (`contents: read`, write permissions only targeted for auto-merge and CodeQL).

### Example Output `--preset quick`

Command:

```bash
python3 -m benchmarks.runner --preset quick --algorithms trial_division,fermat,pollard_rho --samples 1 --timeout 5 --output-dir results
```

Shortened real output (run from 2026-12-21):

```text
Erzeuge Fall 1 von 4
Erzeuge Fall 2 von 4
Erzeuge Fall 3 von 4
Erzeuge Fall 4 von 4
Fall 1 von 12 | [balanced |  32-bit | #1] trial_division         -> ok      (249 µs)
Fall 2 von 12 | [balanced |  32-bit | #1] fermat                 -> ok      (81 µs)
Fall 3 von 12 | [balanced |  32-bit | #1] pollard_rho            -> ok      (83 µs)
Fall 4 von 12 | [balanced |  40-bit | #1] trial_division         -> ok      (4.72 ms)
Fall 5 von 12 | [balanced |  40-bit | #1] fermat                 -> ok      (11 µs)
Fall 6 von 12 | [balanced |  40-bit | #1] pollard_rho            -> ok      (101 µs)
Fall 7 von 12 | [balanced |  48-bit | #1] trial_division         -> ok      (60.76 ms)
Fall 8 von 12 | [balanced |  48-bit | #1] fermat                 -> ok      (9.67 ms)
Fall 9 von 12 | [balanced |  48-bit | #1] pollard_rho            -> ok      (1.45 ms)
Fall 10 von 12 | [balanced |  56-bit | #1] trial_division         -> ok      (1.084 s)
Fall 11 von 12 | [balanced |  56-bit | #1] fermat                 -> ok      (37.07 ms)
Fall 12 von 12 | [balanced |  56-bit | #1] pollard_rho            -> ok      (639 µs)

# 🔐 RSAKnacker — Benchmark & Research Report

- **Config:** Preset=`quick` | Bits=`32,40,48,56` | Samples/Bit=`1` | Timeout=`5.0s`
- **Runner:** 1.2.0 | **Status:** 12 ok, 0 timeout, 0 failed, 0 error

## 🏆 Algorithm Leaderboard

| Rank | Algorithm | Type | Max Bits Factored (test data) | Wins | Timeouts | Avg Speedup vs `pollard_rho` |
|---|---|---|---|---|---|---|
| #1 | `pollard_rho` | 📏 BASE | **56-bit** | 2 | 0 | **1.00×** |
| #2 | `fermat` | 📏 BASE | **56-bit** | 2 | 0 | **0.39×** |
| #3 | `trial_division` | 📏 BASE | **56-bit** | 0 | 0 | **0.02×** |

## 📊 Profile: `balanced`

| Bits | `trial_division` | `fermat` | `pollard_rho` | 🏆 Fastest |
|---|---|---|---|---|
| **32-bit** | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `fermat` (0.00 s) |
| **40-bit** | ✅ 0.00 s | ✅ 0.00 s | ✅ 0.00 s | `fermat` (0.00 s) |
| **48-bit** | ✅ 0.06 s | ✅ 0.01 s | ✅ 0.00 s | `pollard_rho` (0.00 s) |
| **56-bit** | ✅ 1.08 s | ✅ 0.04 s | ✅ 0.00 s | `pollard_rho` (0.00 s) |
```

The run also writes `results/latest.json` and the full `results/summary.md` with percentiles, Mermaid curve and extrapolation.

### CLI Rules

- `--bits` needs whole numbers starting at 16. Duplicate bit sizes are removed and sorted ascending.
- `--preset quick|standard|extreme` selects the bit sizes. A set `--preset` overrides `--bits`.
- `--demo-2048` overrides `--preset`, `--bits`, profile and algorithms.
- `--timeout` must be greater than 0.
- `--samples` must be at least 1.
- Input errors end the runner with exit code 2.
- `--list-algorithms` shows all algorithms with category and description.
- `--version` shows the runner version.
- `--algorithms` rejects duplicate names.
- `--dry-run` builds the test series and shows the cases without measuring.
- `--quiet` suppresses the single lines and the report on the terminal. Errors and warnings still go to `stderr`.
- `--verbose` prints extra debug lines (`benchmarks/log.py`), such as resolved algorithms, preparation time, worker start and output files. `--quiet` and `--verbose` are mutually exclusive.
- `--worker` starts a long-lived server mode: the runner reads JSON lines from `stdin` and answers each line with a JSON line on `stdout`. One isolated worker process stays alive across several jobs. A timeout or crash starts the next worker. Each request has the form `{\"id\": 1, \"n\": 10403, \"algorithms\": [\"fermat\"], \"timeout\": 5}` (`id` and `timeout` are optional; `algorithms` accepts `all`, a comma-separated string or a list). The response contains `ok`, `results`, `worker_restarts`, `worker_pid` or `error`.

```bash
printf '%s\n' '{"id": 1, "n": 10403, "algorithms": ["fermat"], "timeout": 5}' \
  | python3 -m benchmarks.runner --worker
```

- Error and abort messages (`Aborted.`) are consistently in English.
- `--jobs N` computes cases in parallel with N worker processes (default: 1). Values above 1 mark the report as `parallel` and note that single measurements are distorted. `--demo-2048` still runs serially.
- `--csv` also writes `results.csv` with one line per case.
- `--compact-json` writes `latest.json` without indentation and saves space.
- `--bits-file PATH` reads bit sizes from a file (comma, space or lines; `#` comments are ignored).
- `--warmup` runs one warm-up case per algorithm before measurement that does not count into the results.
- `--leaderboard-sort wins|max_bits` chooses the leaderboard order (default: `wins`).
- `--lang de|en` chooses the language of the Markdown report (default: `de`).
- `--color auto|always|never` controls colored terminal output (default: `auto`, only in the terminal).
- `trial_division` uses wheel 510510 by default; the docstring compares wheels 2310, 510510 and 9699690 including startup costs.
- Without `--quiet` the runner shows `Erzeuge Fall x von y` while generating many cases and one compact line per case with `Fall x von y`.
- `--compare PATH` compares the run with an earlier `latest.json` and adds a diff table to report and JSON.
- `--memory-limit-mb N` sets a memory limit in the worker (`RLIMIT_AS`, POSIX only).
- `--cpu-limit-sec N` sets a CPU time limit in the worker (`RLIMIT_CPU`, POSIX only).
- `--no-isolation` computes directly in the main process without worker and without timeout (debugging only); `--jobs` is then ignored.
- `--worker-traceback` stores the full Python traceback in the JSON field `error` on worker errors.
- `--help` shows practical examples for typical runs.
- `--profile unbalanced` generates test numbers with one small factor (about 1/3 of the bits) and one large factor.
- `--input-csv PATH` reads your own test numbers from a CSV file: first column or a header with column `n`. Each line needs a whole number `n >= 4`; empty files, invalid values and duplicates abort with exit code 2. The profile is then called `csv`.
- The native library is preloaded at startup; `latest.json` reports load time (`native_load_sec`), version/fingerprint (`native_library`) and algorithm import time (`algorithm_import_sec`) separately.
- The Python QS grows its sieve interval up to 65536 and documents limits and measurements (`last_stats`) in `algorithms/quadratic_sieve.py`.
- `--dataset-cache DIR` stores generated test series as JSON in `DIR` and reuses them with the same parameters.
- The worker still uses `multiprocessing.Queue`: measured 42.0 µs/message against 23.0 µs/message with `SimpleQueue` (2000 pairs, Python 3.13, arm macOS). `SimpleQueue` has no timeout, no `get_nowait()` and no `cancel_join_thread()`.
- The `spawn` path needs the `if __name__ == "__main__": main()` guard in `benchmarks/runner.py`; a spawn test in `tests/test_algorithms.py` checks the worker round trip.
- `pollard_rho` uses a batch size of 128 by default; `PollardRhoFactorizer(batch_size=...)` allows other values. Measurements and failure causes of `pollard_p1`/`williams_p1` are in the module docstrings.

### Report Symbols

| Symbol | Meaning |
|---|---|
| ✅ | All examples are ok. |
| ⚠️ | Only part of the examples is ok. |
| ⏱️ | Timeout. |
| ❌ | failed or error. |

### Speedup

The preset run `quick` (`32,40,48,56` bit, `balanced`, timeout 12 s, 3 samples) needed about 19 s before. With a reused worker process and wheel-510510 trial division it needs about 3.4 s on a quiet machine. That is roughly 82% less wall-clock time with the same results.

### Troubleshooting

- **Native library missing or no g++**: build `native/libfast_factor.so` with the command above or install g++. Without the C++ library, C++ algorithms fail with a clear message; Python algorithms keep running.
- **Input error, exit code 2**: check `--bits` (from 16), `--timeout` (> 0), `--samples` (>= 1), duplicate `--algorithms` and unknown presets. The message on `stderr` names the wrong argument.
- **Worker restarts or timeout**: `worker_restarts` and `worker_restart_reasons` in `latest.json` show the cause. Raise `--timeout`, check `--memory-limit-mb`/`--cpu-limit-sec` or use `--no-isolation` for debugging.
- **`--repeat` or `--interactive` rejected**: both options need `--demo-2048`.
- **Cache file damaged**: an invalid file under `--dataset-cache DIR` is ignored and regenerated. A matching cache key is reused with the same parameters.
- **Windows or missing POSIX functions**: the worker uses `spawn` instead of `fork` there. `--memory-limit-mb`, `--cpu-limit-sec` and the 2048 demo timers are POSIX only.
- **Color output missing**: in the terminal `--color auto` applies; `--color always` forces colors, `NO_COLOR` turns them off. Under Windows ANSI colors may be missing in the old terminal.
- **Tests or JSON encoder missing**: install dependencies with `python3 -m pip install -r requirements-dev.txt` (tests) or `python3 -m pip install -r requirements.txt` (runtime only). `orjson` is optional; without it the runner uses the standard library.
- **Measurements fluctuate**: use `--jobs 1` for single measurements on a quiet machine. `--jobs` above 1 is marked `parallel` by the report.

### License and Resources

- There is no `LICENSE` file in the repository. Clarify usage rights with the repository owner before reusing the code.
- The project uses only free software and the GitHub Actions free tier. There are no paid APIs or services.
- Benchmarks need local CPU time and memory. `--jobs`, `--memory-limit-mb` and `--cpu-limit-sec` limit or distribute the load.
- The native C++ engine is built for inputs up to 250 bit. The 2048-bit lab test uses artificial close primes and says nothing about regular RSA-2048 keys.
- The optional JSON cache (`--dataset-cache`) and result files live only locally in the chosen directory.

### Files

- `benchmarks/runner.py`: CLI, flow control, worker process, `--worker` server mode, JSON and Markdown output.
- `benchmarks/worker.py`: worker loop, measurement, limits and demo timer.
- `benchmarks/log.py`: logging setup for `--quiet`/`--verbose`.
- `benchmarks/benchmark_diff.py`: diff against a baseline and regression warnings for PR comments.
- `benchmarks/reporting.py`: statistics, formatting and reports.
- `benchmarks/status.py`: shared status constants for runner, worker and comparison.
- `benchmarks/dataset.py`: test case generation and prime test.
- `benchmarks/compare_runs.py`: comparison of two benchmark JSON runs.
- `benchmarks/demo_2048.txt`: stored 2048-bit test numbers.
- `algorithms/`: baselines, ideas, template and C++ binding.
- `native/fast_factor.cpp`: C++20 core.
- `tests/`: unit tests.
- `requirements.txt`: pinned runtime dependency (`orjson`).
- `requirements-dev.txt`: pinned development dependencies (`pytest`, `ruff`, `mypy` and `requirements.txt`).
- `Makefile`: targets `install`, `install-dev`, `test`, `format`, `lint`, `typecheck`, `bench`, `guard`, `hooks`.
- `pyproject.toml`: rules for `ruff` and `mypy`.
- `scripts/install_hooks.sh`: installs the local Slop Guard pre-commit hook.
- `.github/ISSUE_TEMPLATE/new-idea.md`: template for new ideas.
- `.github/dependabot.yml`: monthly, limited update PRs for GitHub Actions and pip (labels/commit prefix).
- `.github/pull_request_template.md`: PR template with test and Slop checklist.
- `CHANGELOG.md`: short change overview by PR.
- `Dockerfile`: reproducible environment with g++ and Python dependencies.
- `.devcontainer/devcontainer.json`: Codespaces/VS Code dev container based on the Dockerfile.
- `scripts/generate_report.py`: reproducible run for `REPORT.md` (fixed seed, ≥5 samples).
- `REPORT.md`: generated benchmark report with measurements and environment.
- `IDEAS.md`: list of improvement ideas.

### New CLI Options (Round 2)

- `--list-profiles` lists all profiles with a description and exits before measurement.
- `--list-presets` lists all presets (`quick`, `standard`, `extreme`) with their bit sizes and exits before measurement.
- `--fail-fast` stops the series after the first timeout (serial runs).
- `--output-dir` accepts `~` and rejects a path that is not a directory: if the path points to a file, the runner exits with code 2.
- `--compare` also accepts a directory; the runner reads `latest.json` in that directory.
- `--json-only` writes only `latest.json` (and `results.csv` with `--csv`) but no Markdown report.
- `--max-failed-rows N` limits the failed-case table rows (default: 20); a hint line sums up the rest.
- `--leaderboard-top N` shows only the first N leaderboard rows. `--max-failed-rows` and `--leaderboard-top` must be at least 1.
- `--jobs > 1` together with `--no-isolation` prints a warning and runs in the main process.
- `--worker` cannot be combined with `--dry-run`, `--demo-2048`, `--repeat` or `--interactive`. An invalid request gets `ok: false`, the request `id` and an `error` text from the worker server.
- `RSAKNACKER_LANG=de|en` sets the default report language when `--lang` is missing; other values fall back to `de`.
- `latest.json` now contains `status_counts` with all four statuses. The report footer shows `Generated: ...` in UTC; the report parameter `generated_at` makes the report deterministic.

| Profile | Description |
|---|---|
| `balanced` | Two primes of about the same size. |
| `close_primes` | Two primes with a small gap (Fermat-friendly). |
| `smooth` | `p - 1` is a product of small primes (p-1-friendly). |
| `unbalanced` | One small prime (about 1/3 of the bits) and one large prime. |

### Environment Variables

- `NO_COLOR`: disables color output for `--color auto`.
- `RSAKNACKER_LANG`: `de` or `en` as the default for `--lang`.
- `GITHUB_STEP_SUMMARY`: file for the job summary; the runner appends the Markdown report once per run.

### Troubleshooting Round 2

- **`--output-dir` is a file**: `--output-dir` must be a directory ("not a file"). If the path points to a file, the runner exits with code 2. `~` in the path is expanded.
- **`--compare` with a directory**: A directory is read as `latest.json` in that directory. If the file is missing, the runner exits with code 2.
- **`--json-only` without a report**: With `--json-only` no `summary.md` is written. The runner writes only `latest.json` and, with `--csv`, also `results.csv`.

Open improvements are listed in [IDEAS.md](IDEAS.md).
