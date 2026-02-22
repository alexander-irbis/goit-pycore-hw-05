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

![Small n](charts/small_n_(n=25).png)
![Large n cold](charts/large_n_(n=5000,_cold).png)
![Large n warm](charts/large_n_(n=5000,_warm).png)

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

#### Sequential generation

Generating the full sequence F(0)..F(n-1) via `[fib(i) for i in range(n)]`:

| Variant | Cold | Warm |
|---|---|---|
| `fibonacci_generator()` + `islice` | 457 µs | — |
| `caching_fibonacci()` | 1.933 ms | 494 µs |
| `decorated_fibonacci` | — | 1.253 ms |
| `stdlib_cached_fibonacci` | — | 283 µs |
| `generator_cached_fibonacci()` | 1.246 ms | 442 µs |

**Cold** — factory creates a fresh instance per iteration (empty cache).
Singletons (`decorated`, `stdlib_cached`) have no cold column because their
module-level caches are already warm from earlier benchmark sections.

**Warm** — cache is pre-filled to F(n-1); all calls are pure lookups.

The pure generator is the fastest cold-start option — it yields values directly
from O(1) state (`a, b = b, a + b`) with no dict overhead.  With warm caches,
`stdlib_cached_fibonacci` is the overall winner: its C-level dict makes 5000
lookups cheaper than 5000 Python-level `yield` + arithmetic steps.

`caching` and `generator_cached` converge to ~450–500 µs when warm — close to
the pure generator — since every call is a simple Python dict lookup
(`cache[n]` with an `int` key).

`decorated_fibonacci` remains the slowest even when warm (1.25 ms) because of
the `@memoize` wrapper overhead.  The generic `wrapper(*args, **kwargs)`
signature forces three extra operations on every call:

1. Python packs the argument into a tuple via `*args` → `(n,)`
2. `tuple(sorted(kwargs.items()))` → `()` (always empty, but still evaluated)
3. `args + ()` → allocates a new tuple `(n,)` used as the dict key

So each call creates intermediate tuple objects and does a dict lookup by tuple,
whereas `caching_fibonacci` does a direct `cache[n]` with an `int` key (no
allocations), and `functools.cache` does the same at C level.

![Sequence](charts/sequence_f(0)..f(4999).png)

#### Takeaway

`functools.cache` is both the fastest and the simplest memoization approach —
a single decorator, no boilerplate, C-level performance.  It is the right
default choice as long as recursion depth is not a concern.

When the recursion limit becomes a constraint (large n), it is better to switch
to an iterative computation (like `fibonacci_generator`) rather than raise
`sys.setrecursionlimit`.  Given that the task assumes sufficient memory (every
recursive memoized variant already stores all intermediate values), the fastest
approach for random access is to materialize the generator into a `list` and use
it directly.  Index-based access (`list[i]`) is cheaper than key-based lookup
(`dict[n]`), and a sorted list enables iteration over ranges in both directions,
binary search, slicing, and other operations that a dict does not support
efficiently.

### Task #2: generator_numbers — extract real numbers from text

A generator function that iterates over a text string and yields all real
(decimal) numbers found in it.  Per the task spec, numbers are assumed to be
written without errors and clearly separated by spaces on both sides.

| Function | Signature | Purpose |
|---|---|---|
| `generator_numbers` | `(text: str) -> Iterator[Decimal]` | Yield all real numbers from text |
| `sum_profit` | `(text: str, func) -> Decimal` | Sum the numbers extracted by `func` |

**Why `Decimal`**: the task requires extracting "real numbers" without
prescribing a concrete type.  The demonstrated use-case is summing monetary
amounts, where exact decimal arithmetic matters — `Decimal` gives
`1000.01 + 27.45 + 324.00 == 1351.46`, not `1351.4599999999998`.

- Module: `src/goit_pycore_hw_05/generator_numbers.py`
- Tests: `tests/test_generator_numbers.py`

### Task #3: log analysis

A CLI tool that reads a log file, parses each line into structured records,
displays them with syntax highlighting, and prints a live-updating statistics
table at the bottom of the output.

```bash
poetry run python -m goit_pycore_hw_05.log_analysis data/sample.log
poetry run python -m goit_pycore_hw_05.log_analysis data/server.log --level error
poetry run python -m goit_pycore_hw_05.log_analysis data/server.log --severity warning
poetry run python -m goit_pycore_hw_05.log_analysis data/sample.log --simulate
poetry run python -m goit_pycore_hw_05.log_analysis data/sample.log --follow
```

Log format: `YYYY-MM-DD HH:MM:SS LEVEL Message text.`

#### Architecture

The processing pipeline is a chain of lazy iterators — no intermediate lists
are materialized:

```
file -> iter_lines -> parse_lines -> TokenCounter -> filter_by_level/severity -> output
```

Each line is either parsed into a `LogEntry` (frozen dataclass) or wrapped as a
`ParseError`.  The union type `LogToken = LogEntry | ParseError` flows through
the entire pipeline.  `TokenCounter` is a pass-through iterator that counts
tokens by level as they stream through, feeding the stats table without
buffering.  It sits before the filter so the stats table always reflects the
full file, regardless of which entries are displayed.

#### Features

| Feature | Description |
|---|---|
| `--level LEVEL` | Show only entries of the given level (`debug`, `info`, `warning`, `error`, `broken`) |
| `--severity LEVEL` | Show entries at the given level or higher (e.g. `--severity warning` shows WARNING + ERROR) |
| `--follow` / `-f` | Watch the file for new appended lines (like `tail -f`) |
| `--simulate` | Replay the file with random delays, simulating a live log stream |
| `--no-color` | Disable colored output |
| Live stats table | Stats table floats at the bottom, updating after each token via ANSI cursor control |
| Numeric highlighting | Words containing digits are highlighted in the log message |
| Graceful error handling | Missing files and access errors produce a clean message, not a traceback |

`--level` and `--severity` are mutually exclusive.  `--follow` and `--simulate`
are mutually exclusive.  The live stats table is automatically disabled when
stdout is not a TTY or `--no-color` is set (falls back to printing the table
once at the end).

#### Live stats table

The stats table stays pinned at the bottom of the terminal while log lines
scroll above it.  The trick: before each new log line, the table is erased
(ANSI cursor-up + clear-to-end), the log line is printed normally, and the
table is redrawn with updated counts.  This works in both batch and streaming
modes.

```
2024-01-22 08:30:01 INFO    User logged in successfully.
2024-01-22 08:45:23 DEBUG   Attempting to connect to the database.
2024-01-22 09:00:45 ERROR   Database connection failed.

Рівень логування | Кількість
-----------------|----------
ERROR            | 1
WARNING          | 0
INFO             | 1
DEBUG            | 1
BROKEN           | 0
TOTAL            | 3
```

- Module: `src/goit_pycore_hw_05/log_analysis.py`
- Tests: `tests/test_log_analysis.py`
- Sample data: `data/sample.log` (10 lines), `data/server.log` (500 lines, 4 broken)

### Task #4: assistant bot (imported from hw-04)

The assistant bot from `goit-pycore-hw-04` is imported for use in this
homework's Task #4.  Package imports were updated from
`goit_pycore_hw_04` to `goit_pycore_hw_05`; the code was then refactored
to improve the internal architecture.

#### Refactoring changes (vs hw-04)

| Change | Before | After |
|---|---|---|
| Theme location | `colorize: bool` threaded through `run()`, `handle_help()`, `iter_help_lines()`, `format_prompt()` | `theme` is a field of `IO` with a `_NO_COLOR` default; functions read `io.theme` |
| Error handling | Inline `try/except` in the dispatch loop | `_handle_errors` helper wraps handler calls in `run()` |
| Error scope | Caught `TypeError`, `ValueError` | Catches `BotUsageError`, `BotExecutionError` (domain errors) and `Exception` (unexpected errors) — the helper is the top-level error boundary for the interactive loop, so the session continues instead of crashing |

#### Error handling: decorator vs helper vs inline

The assignment asks for a decorator-based error handler.  This section
documents the trade-offs of three approaches we considered.

**Decorator on handler definitions** (`@_handle_errors` on `add_phone`,
etc.) — the cleanest call site in `run()`, but breaks testability:
tests that call handlers directly can no longer `except BotExecutionError`
because the decorator swallows all exceptions.

**Decorator applied in `run()`** (current implementation) — handlers
stay clean, tests work, but the error handling is hidden behind
`safe_commands = {name: _handle_errors(handler) ...}`.  Reading `run()`
you see `handler(*argv[1:], ...)` with no `try/except` — the error
boundary is invisible at the call site.

**Helper function called explicitly** — the ideal middle ground:

```python
handler = commands.get(cmd)
_handle_errors(handler, *argv[1:], state=state, io=io)
```

Error handling is visible at the call site.  Handlers remain clean
functions that raise exceptions normally.  Tests call handlers directly.
No wrapper dict, no closure.

Explicit is better than implicit — and this matters *more* at scale,
not less.  In large codebases, decorators and wrappers that hide
control flow make it hard to trace who calls what with which arguments.
IDEs lose the ability to follow the call chain, and developers spend
time hunting through configuration layers and indirection just to
understand what happens at a single call site.

The current code uses the decorator approach (per the assignment), but
for a real project the explicit helper call would be preferable.

- Module: `src/goit_pycore_hw_05/assistant_bot.py`
- Tests: `tests/test_assistant_bot_*.py`
