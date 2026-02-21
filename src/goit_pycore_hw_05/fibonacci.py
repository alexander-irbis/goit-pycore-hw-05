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
