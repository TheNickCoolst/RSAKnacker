from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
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
    return f"{seconds:.3f} s"


def build_markdown_report(
    results: list[CaseResult],
    bit_sizes: list[int],
    algo_names: list[str],
    profiles: list[str],
    timeout: float,
    samples: int,
) -> str:
    lines: list[str] = [
        "# 🔐 RSAKnacker Benchmark Report",
        "",
        f"- **Timestamp (UTC):** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"- **Python:** {platform.python_version()} | **CPU:** {platform.processor() or platform.machine()} ({os.cpu_count()} cores)",
        f"- **Config:** Bits=`{','.join(map(str, bit_sizes))}` | Samples/Bit=`{samples}` | Timeout=`{timeout}s`",
        "",
    ]

    for prof in profiles:
        lines.append(f"## Profile: `{prof}`")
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
                subset = [
                    r
                    for r in results
                    if r.profile == prof and r.bits == bits and r.algorithm == algo
                ]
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

    # Scaling summary for fastest algorithm per bit size on primary profile
    primary_prof = profiles[0]
    lines.append(f"### 📈 Scaling-Überblick (`{primary_prof}`)")
    lines.append("")
    prev_bits = None
    prev_time = None
    for bits in bit_sizes:
        ok_by_algo: dict[str, float] = {}
        for algo in algo_names:
            subset = [
                r
                for r in results
                if r.profile == primary_prof and r.bits == bits and r.algorithm == algo
            ]
            if subset and all(r.status == "ok" for r in subset):
                ok_by_algo[algo] = sum(r.elapsed_sec for r in subset) / len(subset)
        if not ok_by_algo:
            lines.append(f"- **{bits}-bit:** kein Algorithmus innerhalb von {timeout:g}s erfolgreich")
            continue
        winner, winner_t = min(ok_by_algo.items(), key=lambda kv: kv[1])
        growth = ""
        if prev_time and prev_time > 0 and prev_bits is not None:
            factor = winner_t / prev_time
            growth = f" ({factor:.2f}× vs. {prev_bits}-bit)"
        lines.append(f"- **{bits}-bit:** `{winner}` in **{_format_duration(winner_t)}**{growth}")
        prev_bits = bits
        prev_time = winner_t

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
    # Track timeouts per (algo, profile) so we don't waste CI time running much larger bits
    # after an algorithm already timed out on all samples of a smaller bit size.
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
                        f"{algo.name:18s} -> {res.status:7s} ({_format_duration(res.elapsed_sec)})",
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
