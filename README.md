# goit-pycore-hw-05

## Requirements

- Python 3.14+
- Poetry

## Quick start

```bash
poetry install
poetry run pytest
```

## Git hooks (optional, check-only)

This repository ships a **check-only** hooks set under `.githooks/`:

- `pre-commit`: `ruff format --check` + `ruff check`
- `pre-push`: `pytest`

To activate:

```bash
git config --local core.hooksPath .githooks
chmod +x .githooks/pre-commit .githooks/pre-push
```

## Project layout

- `src/goit_pycore_hw_05/` — package code
- `tests/` — tests

## Tasks

### Task #1: Fibonacci — caching strategies

The naive recursive Fibonacci has exponential time complexity — `F(n)` triggers
`O(2^n)` calls because the same sub-problems are recomputed over and over.
Caching (memoization) eliminates this redundancy: each `F(k)` is computed once
and stored, reducing the complexity to `O(n)` time and `O(n)` space.

The assignment asks for a `caching_fibonacci()` closure with a manual dict
cache.  Beyond that, the solution explores several alternative approaches — from
a custom decorator to `functools.cache` to a generator — to compare trade-offs
side by side:

| Variant | Interface | Strategy |
|---|---|---|
| `naive_fibonacci` | `f(n) -> int` | Plain recursion, no cache |
| `caching_fibonacci()` | `f(n) -> int` | Manual dict cache (closure) |
| `decorated_fibonacci` | `f(n) -> int` | Custom `memoize` decorator |
| `stdlib_cached_fibonacci` | `f(n) -> int` | `functools.cache` |
| `fibonacci_generator()` | `Iterator[int]` | Iterative, O(1) state, sequential only |
| `generator_cached_fibonacci()` | `f(n) -> int` | Dict cache filled by generator |

- Module: `src/goit_pycore_hw_05/fibonacci.py`
- Tests: `tests/test_fibonacci.py`

All callable variants share a single correctness test suite (parametrized via a
`fib` fixture).  Sequence tests verify that every variant produces the same
first 16 Fibonacci numbers.

#### Benchmark

```bash
poetry run python -m goit_pycore_hw_05.benchmark_fibonacci
```

| Variant | n=25 | n=5000 (cold) | n=5000 (warm) |
|---|---|---|---|
| `naive_fibonacci` | 12.387 ms | — | — |
| `caching_fibonacci()` | 4.765 µs | 1.597 ms | 99 ns |
| `decorated_fibonacci` | 265 ns | 265 ns | 247 ns |
| `stdlib_cached_fibonacci` | 86 ns | 89 ns | 63 ns |
| `generator_cached_fibonacci()` | 2.889 µs | 776 µs | 104 ns |

**Cold** — `decorated_fibonacci` and `stdlib_cached_fibonacci` are module-level
singletons whose caches stay warm after the n=25 run, so their "cold" n=5000
values are already cache-hit lookups.  `caching_fibonacci()` and
`generator_cached_fibonacci()` are factory functions — each benchmark iteration
creates a fresh instance, measuring actual computation from scratch.

**Warm** — every variant gets a single pre-warmed instance; all timed iterations
are pure cache-hit lookups.  This reveals the overhead of each caching
mechanism: `functools.cache` (C-level dict, 63 ns) is the fastest, followed by
plain `dict` lookups (`caching` and `generator_cached`, ~100 ns), and the
`@memoize` wrapper is slowest due to tuple-key construction per call (247 ns).

#### Recursion depth

All recursive variants (`naive`, `caching`, `decorated`, `stdlib_cached`) are
limited by the Python recursion limit (default 1000).  The `@memoize` decorator
wraps each call in an extra Python frame (`wrapper` → `fn`), effectively
doubling the frame count — `decorated_fibonacci(n)` needs ~2n stack frames on a
cold start.  `functools.cache` is implemented in C and does not add an extra
Python frame, so `stdlib_cached_fibonacci(n)` needs ~n frames.

`generator_cached_fibonacci` is the only variant that does not use recursion at
all — it advances an iterative generator in a `while` loop, so it is not
constrained by the recursion limit and can handle arbitrarily large n values.
