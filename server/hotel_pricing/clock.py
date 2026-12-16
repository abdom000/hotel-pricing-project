"""Dates in Kazan (docs/06, "Entities")."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

KAZAN = ZoneInfo("Europe/Moscow")


def kazan_date(moment: datetime) -> date:
    return moment.astimezone(KAZAN).date()


def last_calendar_day(today: date) -> date:
    """The calendar shows 365 days in a row, and the first one is today (FR-12)."""
    return today + timedelta(days=364)
