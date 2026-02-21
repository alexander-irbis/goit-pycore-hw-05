import functools
from collections.abc import Callable, Iterator
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


def naive_fibonacci(n: int) -> int:
    """Return the n-th Fibonacci number (naive recursive).

    Domain: n >= 0.  The Fibonacci sequence can be extended to negative
    indices (negafibonacci), but that is out of scope here.
    """
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    if n < 2:
        return n
    return naive_fibonacci(n - 1) + naive_fibonacci(n - 2)


def caching_fibonacci() -> Callable[[int], int]:
    """Return a Fibonacci function backed by a manual dictionary cache."""
    cache: dict[int, int] = {}

    def fibonacci(n: int) -> int:
        if n < 0:
            raise ValueError(f"n must be non-negative, got {n}")
        if n in cache:
            return cache[n]
        if n < 2:
            result = n
        else:
            result = fibonacci(n - 1) + fibonacci(n - 2)
        cache[n] = result
        return result

    return fibonacci


def memoize(fn: Callable[P, R]) -> Callable[P, R]:
    """Simple memoization decorator with a dictionary cache."""
    cache: dict[tuple, R] = {}

    @functools.wraps(fn)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        key = args + tuple(sorted(kwargs.items()))
        if key not in cache:
            cache[key] = fn(*args, **kwargs)
        return cache[key]

    return wrapper


@memoize
def decorated_fibonacci(n: int) -> int:
    """Return the n-th Fibonacci number (memoized via decorator)."""
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    if n < 2:
        return n
    return decorated_fibonacci(n - 1) + decorated_fibonacci(n - 2)


@functools.cache
def stdlib_cached_fibonacci(n: int) -> int:
    """Return the n-th Fibonacci number (memoized via functools.cache)."""
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    if n < 2:
        return n
    return stdlib_cached_fibonacci(n - 1) + stdlib_cached_fibonacci(n - 2)


def fibonacci_generator() -> Iterator[int]:
    """Yield Fibonacci numbers F(0), F(1), F(2), ... indefinitely.

    Unlike the memoized variants (which cache computed values for random
    access), the generator carries only the minimal recurrence state (a, b)
    needed to produce the next value.  This makes it O(1) memory and very
    efficient for its specific use case — sequential generation — but it
    cannot look up an arbitrary F(n) without iterating from the start.
    """
    a, b = 0, 1
    while True:
        yield a
        a, b = b, a + b


def generator_cached_fibonacci() -> Callable[[int], int]:
    """Return a Fibonacci function that uses a generator to fill its cache.

    Combines the best of both worlds: random access by index (like the
    memoized variants) with the efficient sequential generation of the
    generator.  When F(n) is requested and not yet cached, the internal
    generator advances to fill all values up to n.
    """
    cache: dict[int, int] = {}
    gen = fibonacci_generator()
    last_index = -1

    def fibonacci(n: int) -> int:
        nonlocal last_index
        if n < 0:
            raise ValueError(f"n must be non-negative, got {n}")
        while last_index < n:
            last_index += 1
            cache[last_index] = next(gen)
        return cache[n]

    return fibonacci
