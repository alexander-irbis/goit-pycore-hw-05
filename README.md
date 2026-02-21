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
