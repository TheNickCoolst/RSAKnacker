from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import platform
import time

from algorithms import ALGORITHMS, get_algorithms
from algorithms.base import verify_factors
from benchmarks.dataset import RSACase, generate_suite


@dataclass
class CaseResult:
    algorithm: str
    category: str
    profile: str
    bits: int
    sample_index: int
    n: str
    status: str  # "ok", "timeout", "failed", "error"
    elapsed_sec: float
    factors: list[str] | None = None
    error: str | None = None


def _worker_run(algo_name: str, n: int, queue: mp.Queue) -> None:
    try:
        algo = ALGORITHMS[algo_name]
        t0 = time.perf_counter()
        res = algo.factor(n)
        elapsed = time.perf_counter() - t0
        if verify_factors(n, res):
            p, q = res  # type: ignore[misc]
            queue.put(("ok", elapsed, [str(min(p, q)), str(max(p, q))], None))
        else:
            queue.put(("failed", elapsed, None, f"Invalid result: {res}"))
    except Exception as exc:
        queue.put(("error", 0.0, None, f"{type(exc).__name__}: {exc}"))


def run_single_case(algo_name: str, category: str, case: RSACase, timeout: float) -> CaseResult:
    ctx = mp.get_context("spawn")
    queue: mp.Queue = ctx.Queue()
    proc = ctx.Process(target=_worker_run, args=(algo_name, case.n, queue))
    proc.start()
    proc.join(timeout=timeout)

    if proc.is_alive():
        proc.terminate()
        proc.join(timeout=2.0)
        if proc.is_alive():
            proc.kill()
            proc.join()
        return CaseResult(
            algorithm=algo_name,
            category=category,
            profile=case.profile,
            bits=case.bits,
            sample_index=case.sample_index,
            n=str(case.n),
            status="timeout",
            elapsed_sec=timeout,
        )

    if not queue.empty():
        status, elapsed, factors, err = queue.get()
        return CaseResult(
            algorithm=algo_name,
            category=category,
            profile=case.profile,
            bits=case.bits,
            sample_index=case.sample_index,
            n=str(case.n),
            status=status,
            elapsed_sec=elapsed,
            factors=factors,
            error=err,
        )

    return CaseResult(
        algorithm=algo_name,
        category=category,
        profile=case.profile,
        bits=case.bits,
        sample_index=case.sample_index,
        n=str(case.n),
        status="error",
        elapsed_sec=0.0,
        error="Worker exited without returning a result",
    )


def _format_duration(seconds: float) -> str:
    if seconds < 0.001:
        return f"{seconds * 1_000_000:.0f} µs"
    if seconds < 1.0:
        return f"{seconds * 1_000:.2f} ms"
    if seconds < 60.0:
        return f"{seconds:.3f} s"
    if seconds < 3600.0:
        return f"{seconds / 60.0:.1f} min"
    if seconds < 86400.0:
        return f"{seconds / 3600.0:.1f} h"
    days = seconds / 86400.0
    if days < 365.25:
        return f"{days:.1f} d"
    years = days / 365.25
    if years < 1e6:
        return f"{years:,.1f} yr"
    return f"{years:.2e} yr"


def _fit_log2_linear(xs: list[float], ys_sec: list[float]) -> tuple[float, float] | None:
    """Fit log2(T) = slope * x + intercept via ordinary least squares."""
    if len(xs) < 2:
        return None
    ys = [math.log2(max(y, 1e-7)) for y in ys_sec]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    denom = sum((x - mx) ** 2 for x in xs)
    if denom <= 0:
        return None
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom
    intercept = my - slope * mx
    return slope, intercept


def _format_extrapolated_log2(log2_sec: float) -> str:
    if log2_sec < 40:
        return _format_duration(2.0 ** log2_sec)
    # Convert log2(seconds) to log10(years)
    log10_years = (log2_sec * math.log10(2.0)) - math.log10(31_557_600.0)
    if log10_years < 12:
        return f"~10^{log10_years:.1f} yr"
    # Age of universe ~ 1.38e10 years (10^10.14 yr)
    return f"~10^{log10_years:.1f} yr (🌌)"


def build_markdown_report(
    results: list[CaseResult],
    bit_sizes: list[int],
    algo_names: list[str],
    profiles: list[str],
    timeout: float,
    samples: int,
) -> str:
    lines: list[str] = [
        "# 🔐 RSAKnacker — Benchmark & Research Report",
        "",
        f"- **Timestamp (UTC):** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"- **Hardware:** Python {platform.python_version()} | `{platform.processor() or platform.machine()}` | **{os.cpu_count()} CPU Cores**",
        f"- **Config:** Bits=`{','.join(map(str, bit_sizes))}` | Samples/Bit=`{samples}` | Timeout=`{timeout}s`",
        "",
    ]

    # Collect per-(profile, algo, bits) average times for OK runs
    avg_map: dict[tuple[str, str, int], float] = {}
    for prof in profiles:
        for algo in algo_names:
            for bits in bit_sizes:
                subset = [r for r in results if r.profile == prof and r.bits == bits and r.algorithm == algo]
                if subset and all(r.status == "ok" for r in subset):
                    avg_map[(prof, algo, bits)] = sum(r.elapsed_sec for r in subset) / len(subset)

    # Leaderboard across all profiles
    lines.append("## 🏆 Algorithm Leaderboard")
    lines.append("")
    lines.append("| Rank | Algorithm | Type | Max Bits Cracked | Wins | Avg Speedup vs `pollard_rho` |")
    lines.append("|---|---|---|---|---|---|")

    algo_stats = []
    for algo in algo_names:
        cat = ALGORITHMS[algo].category
        solved_bits = [b for (p, a, b) in avg_map if a == algo]
        max_bits = max(solved_bits) if solved_bits else 0

        wins = 0
        speedups: list[float] = []
        for prof in profiles:
            for bits in bit_sizes:
                t_algo = avg_map.get((prof, algo, bits))
                if t_algo is None:
                    continue
                all_times = [avg_map[(prof, a, bits)] for a in algo_names if (prof, a, bits) in avg_map]
                if all_times and t_algo == min(all_times):
                    wins += 1
                t_base = avg_map.get((prof, "pollard_rho", bits))
                if t_base and t_algo > 0:
                    speedups.append(t_base / t_algo)

        geo_speedup = (
            math.exp(sum(math.log(s) for s in speedups) / len(speedups))
            if speedups
            else 0.0
        )
        algo_stats.append((max_bits, wins, geo_speedup, algo, cat))

    algo_stats.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    for rank, (max_bits, wins, speedup, algo, cat) in enumerate(algo_stats, start=1):
        badge = "🧪 IDEA" if cat == "idea" else "📏 BASE"
        sp_str = f"**{speedup:.2f}×**" if speedup > 0 else "—"
        mb_str = f"**{max_bits}-bit**" if max_bits > 0 else "—"
        lines.append(f"| #{rank} | `{algo}` | {badge} | {mb_str} | {wins} | {sp_str} |")

    lines.append("")

    # Detailed profile tables
    for prof in profiles:
        lines.append(f"## 📊 Profile: `{prof}`")
        lines.append("")
        header = "| Bits | " + " | ".join(f"`{name}`" for name in algo_names) + " | 🏆 Fastest |"
        sep = "|---|" + "|".join("---" for _ in algo_names) + "|---|"
        lines.append(header)
        lines.append(sep)

        for bits in bit_sizes:
            row_cells = [f"**{bits}-bit**"]
            best_algo = "—"
            best_time = float("inf")

            for algo in algo_names:
                subset = [r for r in results if r.profile == prof and r.bits == bits and r.algorithm == algo]
                ok_runs = [r for r in subset if r.status == "ok"]
                timeouts = [r for r in subset if r.status == "timeout"]

                if ok_runs and len(ok_runs) == len(subset):
                    avg_t = sum(r.elapsed_sec for r in ok_runs) / len(ok_runs)
                    row_cells.append(f"✅ {_format_duration(avg_t)}")
                    if avg_t < best_time:
                        best_time = avg_t
                        best_algo = f"`{algo}` ({_format_duration(avg_t)})"
                elif ok_runs:
                    avg_t = sum(r.elapsed_sec for r in ok_runs) / len(ok_runs)
                    row_cells.append(f"⚠️ {_format_duration(avg_t)} ({len(ok_runs)}/{len(subset)})")
                elif timeouts:
                    row_cells.append(f"⏱️ >{timeout:g}s")
                else:
                    row_cells.append("❌ err")

            row_cells.append(best_algo)
            lines.append("| " + " | ".join(row_cells) + " |")

        lines.append("")

    # Mermaid runtime chart for primary profile (log10 milliseconds)
    primary_prof = profiles[0]
    best_per_bit: list[tuple[int, float]] = []
    for bits in bit_sizes:
        times = [avg_map[(primary_prof, a, bits)] for a in algo_names if (primary_prof, a, bits) in avg_map]
        if times:
            best_per_bit.append((bits, min(times)))

    if len(best_per_bit) >= 2:
        x_labels = ", ".join(f'"{b}b"' for b, _ in best_per_bit)
        y_ms = ", ".join(f"{t * 1000.0:.2f}" for _, t in best_per_bit)
        lines.extend(
            [
                f"## 📈 Fastest Runtime Curve (`{primary_prof}`)",
                "",
                "```mermaid",
                "xychart-beta",
                f'    title "Fastest Factorization Time (ms) — {primary_prof}"',
                f"    x-axis [{x_labels}]",
                '    y-axis "Time (ms)"',
                f"    line [{y_ms}]",
                "```",
                "",
            ]
        )

    # Extrapolation to real-world RSA bit sizes (128, 256, 512, 1024, 2048)
    lines.append(f"## 🔮 Scaling & RSA-2048 Extrapolation (`{primary_prof}`)")
    lines.append("")
    lines.append(
        "*Log-lineare Hochrechnung aus deinen gemessenen Laufzeiten — zeigt, wie sich jeder Algorithmus bis RSA-2048 verhält:*"
    )
    lines.append("")
    lines.append("| Algorithm | Growth / +8 Bits | Est. RSA-128 | Est. RSA-256 | Est. RSA-512 | Est. RSA-1024 | Est. RSA-2048 |")
    lines.append("|---|---|---|---|---|---|---|")

    for algo in algo_names:
        pts = [(float(b), avg_map[(primary_prof, algo, b)]) for b in bit_sizes if (primary_prof, algo, b) in avg_map]
        # Skip tiny noisy < 1 ms points if we have >= 2 larger points
        clean_pts = [(b, t) for b, t in pts if t >= 0.0005]
        fit_pts = clean_pts if len(clean_pts) >= 2 else pts
        fit = _fit_log2_linear([p[0] for p in fit_pts], [p[1] for p in fit_pts])
        if fit is None:
            continue
        slope, intercept = fit
        # Clamp negative slope from tiny measurement noise
        slope = max(slope, 0.05)
        growth_8 = 2.0 ** (slope * 8.0)
        ests = [_format_extrapolated_log2(slope * target + intercept) for target in (128, 256, 512, 1024, 2048)]
        lines.append(f"| `{algo}` | **{growth_8:.2f}×** | " + " | ".join(ests) + " |")

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run RSA factorization benchmarks.")
    parser.add_argument("--bits", default="32,40,48,56,64", help="Comma-separated RSA bit sizes")
    parser.add_argument("--algorithms", default="all", help="Comma-separated algorithm names or 'all'")
    parser.add_argument(
        "--profile",
        default="balanced",
        choices=["balanced", "close_primes", "smooth", "all"],
        help="RSA key generation profile",
    )
    parser.add_argument("--timeout", type=float, default=15.0, help="Per-case timeout in seconds")
    parser.add_argument("--samples", type=int, default=3, help="Number of RSA keys per bit size")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    parser.add_argument("--output-dir", default="results", help="Directory for JSON & Markdown output")
    args = parser.parse_args()

    bit_sizes = [int(b.strip()) for b in args.bits.split(",") if b.strip()]
    algos = get_algorithms(args.algorithms)
    algo_names = [a.name for a in algos]
    cases = generate_suite(bit_sizes=bit_sizes, samples=args.samples, profile=args.profile, seed=args.seed)
    profiles = ["balanced", "close_primes", "smooth"] if args.profile == "all" else [args.profile]

    results: list[CaseResult] = []
    timed_out_bit: dict[tuple[str, str], int] = {}

    for prof in profiles:
        for bits in bit_sizes:
            bit_cases = [c for c in cases if c.profile == prof and c.bits == bits]
            for algo in algos:
                if (algo.name, prof) in timed_out_bit and bits > timed_out_bit[(algo.name, prof)]:
                    for case in bit_cases:
                        results.append(
                            CaseResult(
                                algorithm=algo.name,
                                category=algo.category,
                                profile=case.profile,
                                bits=case.bits,
                                sample_index=case.sample_index,
                                n=str(case.n),
                                status="timeout",
                                elapsed_sec=args.timeout,
                            )
                        )
                    continue

                algo_bit_results: list[CaseResult] = []
                for case in bit_cases:
                    res = run_single_case(algo.name, algo.category, case, timeout=args.timeout)
                    print(
                        f"[{prof} | {bits:3d}-bit | #{case.sample_index}] "
                        f"{algo.name:22s} -> {res.status:7s} ({_format_duration(res.elapsed_sec)})",
                        flush=True,
                    )
                    results.append(res)
                    algo_bit_results.append(res)

                if algo_bit_results and all(r.status == "timeout" for r in algo_bit_results):
                    timed_out_bit[(algo.name, prof)] = bits

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    json_payload = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "config": {
            "bits": bit_sizes,
            "algorithms": algo_names,
            "profile": args.profile,
            "timeout": args.timeout,
            "samples": args.samples,
            "seed": args.seed,
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
        },
        "results": [asdict(r) for r in results],
    }
    (out_dir / "latest.json").write_text(json.dumps(json_payload, indent=2), encoding="utf-8")

    md_report = build_markdown_report(
        results=results,
        bit_sizes=bit_sizes,
        algo_names=algo_names,
        profiles=profiles,
        timeout=args.timeout,
        samples=args.samples,
    )
    (out_dir / "summary.md").write_text(md_report, encoding="utf-8")
    print("\n" + md_report)

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as fh:
            fh.write(md_report + "\n")


if __name__ == "__main__":
    main()
