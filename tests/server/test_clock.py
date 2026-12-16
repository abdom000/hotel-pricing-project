"""Phase 3: "today" is the date in Kazan (docs/06, "Entities": Moscow time)."""

from datetime import UTC, date, datetime

import pytest

from hotel_pricing.clock import kazan_date

pytestmark = pytest.mark.phase(3)


@pytest.mark.parametrize(
    ("moment", "expected"),
    [
        (datetime(2026, 12, 16, 9, 0, tzinfo=UTC), date(2026, 12, 16)),
        (datetime(2026, 12, 16, 20, 59, tzinfo=UTC), date(2026, 12, 16)),
        (datetime(2026, 12, 16, 21, 0, tzinfo=UTC), date(2026, 12, 17)),
        (datetime(2026, 12, 16, 23, 30, tzinfo=UTC), date(2026, 12, 17)),
        (datetime(2027, 7, 1, 21, 0, tzinfo=UTC), date(2027, 7, 2)),
    ],
)
def test_today_is_the_date_in_kazan(moment, expected):
    assert kazan_date(moment) == expected
