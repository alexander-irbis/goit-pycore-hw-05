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
) -> None:
    """Benchmark a single variant and print the result."""

    def run() -> None:
        fn = setup()
        fn(n)

    times = timeit.repeat(run, number=iterations, repeat=REPEATS)
    best = min(times) / iterations
    print(f"  {label:<30s}  n={n:<6d}  {_format_time(best)}")


def _bench_warm(
    label: str,
    setup: Callable[[], Callable[[int], int]],
    n: int,
    *,
    iterations: int = 1000,
) -> None:
    """Benchmark a variant with a pre-warmed cache.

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


def _bench_seq(
    label: str,
    run: Callable[[], list[int]],
    n: int,
    *,
    iterations: int = 1000,
) -> None:
    """Benchmark generating the sequence F(0)..F(n-1)."""
    times = timeit.repeat(run, number=iterations, repeat=REPEATS)
    best = min(times) / iterations
    print(f"  {label:<30s}  n={n:<6d}  {_format_time(best)}")


def _format_time(seconds: float) -> str:
    """Format seconds into a human-readable string."""
    if seconds >= 1:
        return f"{seconds:.3f} s"
    if seconds >= 1e-3:
        return f"{seconds * 1e3:.3f} ms"
    if seconds >= 1e-6:
        return f"{seconds * 1e6:.3f} µs"
    return f"{seconds * 1e9:.3f} ns"


def main() -> None:
    # decorated_fibonacci needs ~2*CACHED_N frames; add headroom.
    sys.setrecursionlimit(2 * CACHED_N + 500)

    print(f"Benchmarking Fibonacci (best of {REPEATS} repeats)")
    print()

    # -- Small n: all variants including naive ---------------------------------

    print(f"--- Small n (n={NAIVE_N}) ---")
    print()

    _bench("naive (no cache)", lambda: naive_fibonacci, NAIVE_N, iterations=100)
    _bench("caching (manual dict)", caching_fibonacci, NAIVE_N)
    _bench("decorated (@memoize)", lambda: decorated_fibonacci, NAIVE_N)
    _bench("stdlib (functools.cache)", lambda: stdlib_cached_fibonacci, NAIVE_N)
    _bench("generator + cache", generator_cached_fibonacci, NAIVE_N)

    print()

    # -- Large n: cached variants only ----------------------------------------
    # Note: decorated and stdlib are module-level singletons — after the first
    # call their caches stay warm, so subsequent calls are pure dict lookups.
    # caching() and generator_cached() are factory functions — each _bench call
    # creates a fresh instance, so they always measure cold-start computation.

    print(f"--- Large n (n={CACHED_N}, naive excluded) ---")
    print()

    _bench("caching (manual dict)", caching_fibonacci, CACHED_N)
    _bench("decorated (@memoize)", lambda: decorated_fibonacci, CACHED_N)
    _bench("stdlib (functools.cache)", lambda: stdlib_cached_fibonacci, CACHED_N)
    _bench("generator + cache", generator_cached_fibonacci, CACHED_N)

    print()

    # -- Large n, warm cache: all variants measure a pure cache-hit lookup -----
    # Each factory is called once and warmed with fn(n) before timing.
    # This puts factory-based variants on equal footing with singletons.

    print(f"--- Large n (n={CACHED_N}, warm cache) ---")
    print()

    _bench_warm("caching (manual dict)", caching_fibonacci, CACHED_N)
    _bench_warm("decorated (@memoize)", lambda: decorated_fibonacci, CACHED_N)
    _bench_warm("stdlib (functools.cache)", lambda: stdlib_cached_fibonacci, CACHED_N)
    _bench_warm("generator + cache", generator_cached_fibonacci, CACHED_N)

    print()

    # -- Sequence: generate F(0)..F(n-1) ---------------------------------------
    # Compares different ways to produce the full sequence.
    # Factory variants (caching, generator_cached) create a fresh instance per
    # iteration — cold-start computation.  Singletons (decorated, stdlib_cached)
    # have warm caches from earlier sections, so they measure pure lookup cost.

    print(f"--- Sequence F(0)..F({SEQ_N - 1}) ---")
    print()

    _bench_seq(
        "generator (islice)",
        lambda: list(islice(fibonacci_generator(), SEQ_N)),
        SEQ_N,
        iterations=100,
    )

    def _caching_seq() -> list[int]:
        fib = caching_fibonacci()
        return [fib(i) for i in range(SEQ_N)]

    _bench_seq("caching (cold)", _caching_seq, SEQ_N, iterations=100)

    caching_warm = caching_fibonacci()
    caching_warm(SEQ_N - 1)
    _bench_seq(
        "caching (warm)",
        lambda: [caching_warm(i) for i in range(SEQ_N)],
        SEQ_N,
        iterations=100,
    )

    _bench_seq(
        "decorated (warm)",
        lambda: [decorated_fibonacci(i) for i in range(SEQ_N)],
        SEQ_N,
        iterations=100,
    )
    _bench_seq(
        "stdlib_cached (warm)",
        lambda: [stdlib_cached_fibonacci(i) for i in range(SEQ_N)],
        SEQ_N,
        iterations=100,
    )

    def _gen_cached_seq() -> list[int]:
        fib = generator_cached_fibonacci()
        return [fib(i) for i in range(SEQ_N)]

    _bench_seq("generator_cached (cold)", _gen_cached_seq, SEQ_N, iterations=100)

    gen_cached_warm = generator_cached_fibonacci()
    gen_cached_warm(SEQ_N - 1)
    _bench_seq(
        "generator_cached (warm)",
        lambda: [gen_cached_warm(i) for i in range(SEQ_N)],
        SEQ_N,
        iterations=100,
    )

    print()


if __name__ == "__main__":
    main()
