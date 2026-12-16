"""The module Demand: points, score and level of a day (docs/09, "Modules")."""

from dataclasses import dataclass
from datetime import date
from typing import Literal

from sqlalchemy.orm import Session

Level = Literal["low", "medium", "high"]


@dataclass(frozen=True)
class DayScore:
    date: date
    score: int
    level: Level


def scores(database: Session, first_day: date, last_day: date) -> list[DayScore]:
    """The score of every day from the first to the last one."""
    raise NotImplementedError("phase 3: the demand score")
