"""The module Demand: points, score and level of a day (docs/09, "Modules")."""

import datetime as dt
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from hotel_pricing.database import Table
from hotel_pricing.events import ConfirmedEvent, Impact, confirmed_events

Level = Literal["low", "medium", "high"]
SeasonLevel = Literal["low", "normal", "high"]

# docs/06, "Demand score"
SEASON_POINTS: dict[SeasonLevel, int] = {"low": 0, "normal": 15, "high": 30}
IMPACT_POINTS: dict[Impact, int] = {"small": 15, "medium": 35, "large": 60}
HIGHEST_SCORE = 100


class Holiday(Table):
    __tablename__ = "holidays"

    date: Mapped[dt.date] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(primary_key=True)
    impact: Mapped[Impact]


class Season(Table):
    __tablename__ = "seasons"

    start_date: Mapped[dt.date] = mapped_column(primary_key=True)
    end_date: Mapped[dt.date]
    name: Mapped[str]
    level: Mapped[SeasonLevel]


@dataclass(frozen=True)
class DayScore:
    date: dt.date
    score: int
    level: Level


def scores(database: Session, first_day: dt.date, last_day: dt.date) -> list[DayScore]:
    """The score of every day from the first to the last one. It is calculated every time and never
    stored, so it cannot be out of date (docs/schema-draft.md, "What has no table").
    """
    seasons, holidays = stored_seasons(database), stored_holidays(database)
    events = confirmed_events(database, first_day, last_day)
    days = [first_day + dt.timedelta(days=n) for n in range((last_day - first_day).days + 1)]
    return [score_of(day, seasons, holidays, events) for day in days]


def score_of(
    day: dt.date,
    seasons: Iterable[Season],
    holidays: Iterable[Holiday],
    events: Iterable[ConfirmedEvent],
) -> DayScore:
    """docs/06: season points + points of every holiday and every confirmed event on that day."""
    season: SeasonLevel = "normal"  # a day outside every season (docs/06, "Relations")
    for one in seasons:
        if one.start_date <= day <= one.end_date:
            season = one.level
    impacts = [holiday.impact for holiday in holidays if holiday.date == day]
    impacts += [event.impact for event in events if event.start_date <= day <= event.end_date]
    points = SEASON_POINTS[season] + sum(IMPACT_POINTS[impact] for impact in impacts)
    score = min(points, HIGHEST_SCORE)
    return DayScore(day, score, level_of(score))


def level_of(score: int) -> Level:
    """docs/06, "Recommended price"."""
    if score >= 60:
        return "high"
    if score >= 30:
        return "medium"
    return "low"


def stored_holidays(database: Session) -> Sequence[Holiday]:
    return database.scalars(select(Holiday)).all()


def stored_seasons(database: Session) -> Sequence[Season]:
    return database.scalars(select(Season)).all()


def replace_holidays_and_seasons(
    database: Session, holidays: Iterable[Holiday], seasons: Iterable[Season]
) -> None:
    """Otherwise a renamed holiday would count twice (docs/06, "Deleting")."""
    database.execute(delete(Holiday))
    database.execute(delete(Season))
    database.add_all([*holidays, *seasons])
