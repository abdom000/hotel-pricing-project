"""The module Demand: points, score and level of a day (docs/09, "Modules")."""

import datetime as dt
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from hotel_pricing.database import Table
from hotel_pricing.events import Impact

Level = Literal["low", "medium", "high"]
SeasonLevel = Literal["low", "normal", "high"]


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
    """The score of every day from the first to the last one."""
    raise NotImplementedError("phase 3: the demand score")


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
