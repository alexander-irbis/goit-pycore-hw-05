"""Benchmark Fibonacci implementations.

Usage:
    poetry run python -m goit_pycore_hw_05.benchmark_fibonacci
"""

import sys
import timeit
from collections.abc import Callable
from itertools import islice

from .fibonacci import (
    caching_fibonacci,
    decorated_fibonacci,
    fibonacci_generator,
    generator_cached_fibonacci,
    naive_fibonacci,
    stdlib_cached_fibonacci,
)

# Naive is exponential — n=25 triggers ~240 000 calls, enough to
# demonstrate the slowdown without making the benchmark take minutes.
NAIVE_N = 25
# The @memoize wrapper doubles the frame count (wrapper + fn per call),
# so decorated_fibonacci needs ~2n frames for a cold-start call.
# We raise the recursion limit to allow large n values.
CACHED_N = 5000
# Sequence benchmark: generate F(0)..F(SEQ_N-1).
SEQ_N = 5000

REPEATS = 5


def _bench(
    label: str,
    setup: Callable[[], Callable[[int], int]],
    n: int,
    *,
    iterations: int = 1000,
) -> float:
    """Benchmark a single variant and print the result.  Returns best time."""

    def run() -> None:
        fn = setup()
        fn(n)

    times = timeit.repeat(run, number=iterations, repeat=REPEATS)
    best = min(times) / iterations
    print(f"  {label:<30s}  n={n:<6d}  {_format_time(best)}")
    return best


def _bench_warm(
    label: str,
    setup: Callable[[], Callable[[int], int]],
    n: int,
    *,
    iterations: int = 1000,
) -> float:
    """Benchmark a variant with a pre-warmed cache.  Returns best time.

    Calls setup() once and warms the cache with fn(n) before timing,
    so every timed iteration is a pure cache-hit lookup.
    """
    fn = setup()
    fn(n)  # warm the cache

    def run() -> None:
        fn(n)

    times = timeit.repeat(run, number=iterations, repeat=REPEATS)
    best = min(times) / iterations
    print(f"  {label:<30s}  n={n:<6d}  {_format_time(best)}")
    return best


def _bench_seq(
    label: str,
    run: Callable[[], list[int]],
    n: int,
    *,
    iterations: int = 1000,
) -> float:
    """Benchmark generating the sequence F(0)..F(n-1).  Returns best time."""
    times = timeit.repeat(run, number=iterations, repeat=REPEATS)
    best = min(times) / iterations
    print(f"  {label:<30s}  n={n:<6d}  {_format_time(best)}")
    return best


def _format_time(seconds: float) -> str:
    """Format seconds into a human-readable string."""
    if seconds >= 1:
        return f"{seconds:.3f} s"
    if seconds >= 1e-3:
        return f"{seconds * 1e3:.3f} ms"
    if seconds >= 1e-6:
        return f"{seconds * 1e6:.3f} µs"
    return f"{seconds * 1e9:.3f} ns"


def _to_us(seconds: float) -> float:
    """Convert seconds to microseconds."""
    return seconds * 1e6


def _plot_charts(results: dict[str, dict[str, float]]) -> None:
    """Generate bar charts from benchmark results and save as PNG.

    Imported lazily so matplotlib doesn't interfere with timeit measurements.
    """
    from pathlib import Path

    import matplotlib.pyplot as plt

    charts_dir = Path(__file__).resolve().parent.parent.parent / "charts"
    charts_dir.mkdir(exist_ok=True)

    bar_color = "#4C72B0"

    def _save_bar_chart(
        data: dict[str, float],
        title: str,
        filename: str,
        *,
        sort: bool = True,
    ) -> None:
        if sort:
            items = sorted(data.items(), key=lambda kv: kv[1], reverse=True)
        else:
            items = list(data.items())
        labels = [k for k, _ in items]
        values = [_to_us(v) for _, v in items]

        fig, ax = plt.subplots(figsize=(10, max(4, len(labels) * 0.7)))
        bars = ax.barh(labels, values, color=bar_color)
        ax.set_xlabel("Time (µs)")
        ax.set_title(title)
        ax.invert_yaxis()

        for bar, val in zip(bars, values):
            ax.text(
                bar.get_width(),
                bar.get_y() + bar.get_height() / 2,
                f"  {_format_time(val / 1e6)}",
                va="center",
                fontsize=9,
            )

        ax.set_xlim(right=max(values) * 1.25)
        fig.tight_layout()
        path = charts_dir / filename
        fig.savefig(path, dpi=150)
        plt.close(fig)
        print(f"  Saved {path}")

    for section_name, data in results.items():
        filename = section_name.replace(" ", "_").lower() + ".png"
        is_sequence = section_name.startswith("Sequence")
        _save_bar_chart(data, section_name, filename, sort=not is_sequence)


def main() -> None:
    # decorated_fibonacci needs ~2*CACHED_N frames; add headroom.
    sys.setrecursionlimit(2 * CACHED_N + 500)

    results: dict[str, dict[str, float]] = {}

    print(f"Benchmarking Fibonacci (best of {REPEATS} repeats)")
    print()

    # -- Small n: all variants including naive ---------------------------------

    print(f"--- Small n (n={NAIVE_N}) ---")
    print()

    section: dict[str, float] = {}
    section["naive"] = _bench(
        "naive (no cache)", lambda: naive_fibonacci, NAIVE_N, iterations=100
    )
    section["caching"] = _bench("caching (manual dict)", caching_fibonacci, NAIVE_N)
    section["decorated"] = _bench(
        "decorated (@memoize)", lambda: decorated_fibonacci, NAIVE_N
    )
    section["stdlib_cached"] = _bench(
        "stdlib (functools.cache)", lambda: stdlib_cached_fibonacci, NAIVE_N
    )
    section["generator_cached"] = _bench(
        "generator + cache", generator_cached_fibonacci, NAIVE_N
    )
    results[f"Small n (n={NAIVE_N})"] = section

    print()

    # -- Large n: cached variants only ----------------------------------------
    # Note: decorated and stdlib are module-level singletons — after the first
    # call their caches stay warm, so subsequent calls are pure dict lookups.
    # caching() and generator_cached() are factory functions — each _bench call
    # creates a fresh instance, so they always measure cold-start computation.

    print(f"--- Large n (n={CACHED_N}, naive excluded) ---")
    print()

    section = {}
    section["caching"] = _bench("caching (manual dict)", caching_fibonacci, CACHED_N)
    section["decorated"] = _bench(
        "decorated (@memoize)", lambda: decorated_fibonacci, CACHED_N
    )
    section["stdlib_cached"] = _bench(
        "stdlib (functools.cache)", lambda: stdlib_cached_fibonacci, CACHED_N
    )
    section["generator_cached"] = _bench(
        "generator + cache", generator_cached_fibonacci, CACHED_N
    )
    results[f"Large n (n={CACHED_N}, cold)"] = section

    print()

    # -- Large n, warm cache: all variants measure a pure cache-hit lookup -----
    # Each factory is called once and warmed with fn(n) before timing.
    # This puts factory-based variants on equal footing with singletons.

    print(f"--- Large n (n={CACHED_N}, warm cache) ---")
    print()

    section = {}
    section["caching"] = _bench_warm(
        "caching (manual dict)", caching_fibonacci, CACHED_N
    )
    section["decorated"] = _bench_warm(
        "decorated (@memoize)", lambda: decorated_fibonacci, CACHED_N
    )
    section["stdlib_cached"] = _bench_warm(
        "stdlib (functools.cache)", lambda: stdlib_cached_fibonacci, CACHED_N
    )
    section["generator_cached"] = _bench_warm(
        "generator + cache", generator_cached_fibonacci, CACHED_N
    )
    results[f"Large n (n={CACHED_N}, warm)"] = section

    print()

    # -- Sequence: generate F(0)..F(n-1) ---------------------------------------
    # Compares different ways to produce the full sequence.
    # Factory variants (caching, generator_cached) create a fresh instance per
    # iteration — cold-start computation.  Singletons (decorated, stdlib_cached)
    # have warm caches from earlier sections, so they measure pure lookup cost.

    print(f"--- Sequence F(0)..F({SEQ_N - 1}) ---")
    print()

    section = {}

    # -- generator: pure iteration, no cache ---
    section["generator (islice)"] = _bench_seq(
        "generator (islice)",
        lambda: list(islice(fibonacci_generator(), SEQ_N)),
        SEQ_N,
        iterations=100,
    )

    # -- caching: cold / warm ---
    def _caching_seq() -> list[int]:
        fib = caching_fibonacci()
        return [fib(i) for i in range(SEQ_N)]

    section["caching (cold)"] = _bench_seq(
        "caching (cold)", _caching_seq, SEQ_N, iterations=100
    )

    caching_warm = caching_fibonacci()
    caching_warm(SEQ_N - 1)
    section["caching (warm)"] = _bench_seq(
        "caching (warm)",
        lambda: [caching_warm(i) for i in range(SEQ_N)],
        SEQ_N,
        iterations=100,
    )

    # -- generator_cached: cold / warm ---
    def _gen_cached_seq() -> list[int]:
        fib = generator_cached_fibonacci()
        return [fib(i) for i in range(SEQ_N)]

    section["gen_cached (cold)"] = _bench_seq(
        "gen_cached (cold)", _gen_cached_seq, SEQ_N, iterations=100
    )

    gen_cached_warm = generator_cached_fibonacci()
    gen_cached_warm(SEQ_N - 1)
    section["gen_cached (warm)"] = _bench_seq(
        "gen_cached (warm)",
        lambda: [gen_cached_warm(i) for i in range(SEQ_N)],
        SEQ_N,
        iterations=100,
    )

    # -- decorated: warm only (singleton) ---
    section["decorated (warm)"] = _bench_seq(
        "decorated (warm)",
        lambda: [decorated_fibonacci(i) for i in range(SEQ_N)],
        SEQ_N,
        iterations=100,
    )

    # -- stdlib_cached: warm only (singleton) ---
    section["stdlib_cached (warm)"] = _bench_seq(
        "stdlib_cached (warm)",
        lambda: [stdlib_cached_fibonacci(i) for i in range(SEQ_N)],
        SEQ_N,
        iterations=100,
    )

    results[f"Sequence F(0)..F({SEQ_N - 1})"] = section

    print()

    # -- Charts ----------------------------------------------------------------

    print("Generating charts...")
    print()
    _plot_charts(results)
    print()


if __name__ == "__main__":
    main()
