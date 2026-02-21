from collections.abc import Callable
from itertools import islice

import pytest

from goit_pycore_hw_05.fibonacci import (
    caching_fibonacci,
    decorated_fibonacci,
    fibonacci_generator,
    generator_cached_fibonacci,
    naive_fibonacci,
    stdlib_cached_fibonacci,
)

FIRST_16 = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610]


@pytest.fixture(
    params=["naive", "caching", "decorated", "stdlib_cached", "generator_cached"],
    ids=["naive", "caching", "decorated", "stdlib_cached", "generator_cached"],
)
def fib(request: pytest.FixtureRequest) -> Callable[[int], int]:
    """Yield a fibonacci function for each implementation."""
    if request.param == "naive":
        return naive_fibonacci
    if request.param == "caching":
        return caching_fibonacci()
    if request.param == "decorated":
        return decorated_fibonacci
    if request.param == "stdlib_cached":
        return stdlib_cached_fibonacci
    if request.param == "generator_cached":
        return generator_cached_fibonacci()
    raise ValueError(f"Unknown fibonacci variant: {request.param!r}")


# -- Shared correctness tests (run for both implementations) ------------------


def test_fibonacci_base_cases(fib: Callable[[int], int]):
    assert fib(0) == 0
    assert fib(1) == 1


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (2, 1),
        (3, 2),
        (4, 3),
        (5, 5),
        (6, 8),
        (10, 55),
        (15, 610),
    ],
)
def test_fibonacci_known_values(fib: Callable[[int], int], n: int, expected: int):
    assert fib(n) == expected


def test_fibonacci_negative_raises(fib: Callable[[int], int]):
    with pytest.raises(ValueError, match=r"n must be non-negative"):
        fib(-1)


# -- Sequence tests -----------------------------------------------------------


def test_fibonacci_sequence(fib: Callable[[int], int]):
    assert [fib(i) for i in range(16)] == FIRST_16


def test_fibonacci_generator_sequence():
    assert list(islice(fibonacci_generator(), 16)) == FIRST_16
