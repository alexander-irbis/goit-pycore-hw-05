from decimal import Decimal

import pytest

from goit_pycore_hw_05.generator_numbers import generator_numbers, sum_profit

# -- Test strings --------------------------------------------------------------

EXAMPLE_TEXT = (
    "Загальний дохід працівника складається з декількох частин:"
    " 1000.01 як основний дохід, доповнений додатковими"
    " надходженнями 27.45 і 324.00 доларів."
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            EXAMPLE_TEXT,
            [Decimal("1000.01"), Decimal("27.45"), Decimal("324.00")],
            id="example-3-numbers",
        ),
        pytest.param("", [], id="empty-string"),
        pytest.param(
            "Текст без чисел та значень.",
            [],
            id="no-numbers",
        ),
        pytest.param(
            "Сума 42.00 гривень.",
            [Decimal("42.00")],
            id="single-number",
        ),
        pytest.param(
            "100.50 отримано на рахунок.",
            [Decimal("100.50")],
            id="number-at-start",
        ),
        pytest.param(
            "Залишок на рахунку 250.75",
            [Decimal("250.75")],
            id="number-at-end",
        ),
        pytest.param(
            "Ціна:100.00 грн",
            [],
            id="glued-to-punctuation",
        ),
        pytest.param(
            "Отримано 1000 одиниць.",
            [],
            id="integer-no-dot",
        ),
        pytest.param(
            "1.01 2.02 3.03 4.04 5.05",
            [
                Decimal("1.01"),
                Decimal("2.02"),
                Decimal("3.03"),
                Decimal("4.04"),
                Decimal("5.05"),
            ],
            id="many-numbers",
        ),
        pytest.param(
            "Дохід 1500.50 та витрати 800.30 і податок 200.20 грн.",
            [Decimal("1500.50"), Decimal("800.30"), Decimal("200.20")],
            id="mixed-tokens",
        ),
    ],
)
def test_generator_numbers(text: str, expected: list[Decimal]):
    assert list(generator_numbers(text)) == expected


def test_generator_numbers_yields_decimals():
    results = list(generator_numbers("Сума 42.00 гривень."))
    assert results
    for value in results:
        assert isinstance(value, Decimal)


# -- sum_profit ----------------------------------------------------------------


def test_sum_profit():
    total = sum_profit(EXAMPLE_TEXT, generator_numbers)
    assert total == Decimal("1351.46")


def test_sum_profit_empty():
    assert sum_profit("", generator_numbers) == Decimal("0")
