import pytest

from goit_pycore_hw_05.fibonacci import naive_fibonacci


def test_naive_fibonacci_base_cases():
    assert naive_fibonacci(0) == 0
    assert naive_fibonacci(1) == 1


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
def test_naive_fibonacci_known_values(n: int, expected: int):
    assert naive_fibonacci(n) == expected


def test_naive_fibonacci_negative_raises():
    with pytest.raises(ValueError, match=r"n must be non-negative"):
        naive_fibonacci(-1)
