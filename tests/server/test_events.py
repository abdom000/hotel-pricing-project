"""The module Events (docs/09, "Modules")."""

import pytest

from hotel_pricing.events import key_of

pytestmark = pytest.mark.phase(2)


@pytest.mark.parametrize(
    ("one", "other", "same"),
    [
        ("Jazz Weekend", "jazz weekend", True),
        ("Фестиваль Еды", "ФЕСТИВАЛЬ ЕДЫ", True),
        ("Jazz Weekend", "  Jazz \t Weekend\n", True),
        ("Jazz Weekend", "Jazz Weekend 2", False),
        ("Jazz Weekend", "JazzWeekend", False),
    ],
)
def test_two_spellings_of_one_name(one, other, same):
    """docs/06, "Invariants": "Two events are the same when they have the same start date and the
    same name, ignoring capital letters and extra spaces."
    """
    assert (key_of(one) == key_of(other)) is same
