"""Extract real numbers from text.

The ``generator_numbers`` generator iterates over all real (decimal) numbers
in a given text string.  Numbers are assumed to be written without errors and
clearly separated by spaces on both sides.

The task requires extracting "real numbers" without prescribing a concrete
type.  ``Decimal`` is chosen over ``float`` because the demonstrated use-case
is summing monetary amounts, where exact decimal arithmetic matters.
"""

import re
from collections.abc import Callable, Iterator
from decimal import Decimal

_NUMBER_RE = re.compile(r"(?<![^\s])\d+\.\d+(?![^\s])")


def generator_numbers(text: str) -> Iterator[Decimal]:
    """Yield all real numbers found in *text* as ``Decimal`` values.

    A "real number" is a token matching ``\\d+\\.\\d+`` that is surrounded by
    whitespace (or sits at a string boundary).  Integer tokens and tokens
    glued to punctuation are ignored.
    """
    for match in _NUMBER_RE.finditer(text):
        yield Decimal(match.group())


def sum_profit(
    text: str,
    func: Callable[[str], Iterator[Decimal]],
) -> Decimal:
    """Return the sum of all numbers extracted from *text* by *func*."""
    return sum(func(text), start=Decimal("0"))
