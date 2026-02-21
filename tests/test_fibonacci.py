from collections.abc import Callable

import pytest

from goit_pycore_hw_05.fibonacci import caching_fibonacci, naive_fibonacci


@pytest.fixture(params=["naive", "caching"], ids=["naive", "caching"])
def fib(request: pytest.FixtureRequest) -> Callable[[int], int]:
    """Yield a fibonacci function for each implementation."""
    if request.param == "naive":
        return naive_fibonacci
    return caching_fibonacci()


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
