"""Phase 3: the recommended price (FR-9, FR-10, INV-1, NFR-5; docs/06, "Recommended price")."""

import pytest

from hotel_pricing.pricing import recommended_price

pytestmark = pytest.mark.phase(3)

LEVELS = ["low", "medium", "high"]


def test_fr_9_the_three_examples():
    """FR-9: "With a base price of 3,000 RUB and a maximum of 5,000 RUB, the recommended price is
    3,000 on a Low day, 3,500 on a Medium day and 4,000 on a High day."
    """
    assert [recommended_price(3000, 5000, level) for level in LEVELS] == [3000, 3500, 4000]


def test_fr_10_the_maximum_price():
    """FR-10: "With a base price of 3,000 RUB and a maximum of 3,800 RUB, the recommended price on
    a High day is 3,800."
    """
    assert recommended_price(3000, 3800, "high") == 3800


@pytest.mark.parametrize(
    ("base", "level", "expected"),
    [
        (5000, "medium", 5900),  # 5,850 is exactly in the middle and is rounded up
        (4970, "medium", 5800),  # 5,814.90
        (5010, "medium", 5900),  # 5,861.70
        (4550, "high", 6100),  # 6,051.50
        (4500, "high", 6000),  # 5,985
        (3050, "low", 3050),  # a Low day is not rounded
        (3333, "low", 3333),
    ],
)
def test_rounding_to_the_nearest_100(base, level, expected):
    assert recommended_price(base, 1_000_000, level) == expected


def test_a_small_price_is_not_rounded_below_the_base_price():
    """40 RUB + 17% is 46.80, and the nearest 100 is 0."""
    assert recommended_price(40, 5000, "medium") == 40


def test_inv_1_the_price_stays_within_the_limits():
    """INV-1: "A recommended price is never below the base price or above the maximum price of its
    room type."
    """
    prices = [1, 49, 50, 99, 100, 101, 2999, 3000, 3050, 4999, 752_000, 999_999, 1_000_000]
    for base in prices:
        for maximum in [price for price in prices if price >= base]:
            for level in LEVELS:
                price = recommended_price(base, maximum, level)
                assert isinstance(price, int)
                assert base <= price <= maximum, (base, maximum, level, price)


def test_a_higher_level_never_gives_a_lower_price():
    for base in range(1, 20_000, 7):
        low, medium, high = (recommended_price(base, 1_000_000, level) for level in LEVELS)
        assert low <= medium <= high, base


def test_the_exact_percentages():
    """With small prices, the rounding would hide one percent more or less."""
    assert [recommended_price(100_000, 1_000_000, level) for level in LEVELS] == [
        100_000,
        117_000,
        133_000,
    ]
