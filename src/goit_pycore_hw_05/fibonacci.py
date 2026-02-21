from collections.abc import Callable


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
