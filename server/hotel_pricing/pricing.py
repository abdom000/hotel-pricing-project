"""The module Pricing: room types and recommended prices (docs/09, "Modules")."""

import datetime as dt
from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Mapped, Session, mapped_column

from hotel_pricing.clock import last_calendar_day
from hotel_pricing.database import Table
from hotel_pricing.demand import Level, scores

# docs/06, "Recommended price": how many percent of the base price
PERCENT: dict[Level, int] = {"low": 100, "medium": 117, "high": 133}


class RoomType(Table):
    __tablename__ = "room_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    hotel_id: Mapped[int]
    name: Mapped[str]
    base_price: Mapped[int]
    max_price: Mapped[int]


@dataclass(frozen=True)
class CalendarDay:
    """One day of OP-5 (docs/11, "Answers")."""

    date: dt.date
    level: Level
    price: int


def room_types_of(database: Session, hotel_id: int) -> list[RoomType]:
    """In alphabetical order. SQLite knows only the order of the Latin letters."""
    found = database.scalars(select(RoomType).where(RoomType.hotel_id == hotel_id))
    return sorted(found, key=lambda room_type: sorting_key(room_type.name))


def sorting_key(name: str) -> str:
    """Neither capital letters nor the dots of "ё" make a difference (docs/11, "Answers")."""
    return name.casefold().replace("ё", "е")  # noqa: RUF001 (both letters are Cyrillic)


def room_type_of(database: Session, hotel_id: int, room_type_id: int) -> RoomType | None:
    """None also when the room type belongs to another hotel (FR-2)."""
    own = (RoomType.id == room_type_id) & (RoomType.hotel_id == hotel_id)
    return database.scalar(select(RoomType).where(own))


def calendar(database: Session, room_type: RoomType, today: dt.date) -> list[CalendarDay]:
    """365 days with the recommended price of this room type (FR-12)."""
    return [
        CalendarDay(
            date=day.date,
            level=day.level,
            price=recommended_price(room_type.base_price, room_type.max_price, day.level),
        )
        for day in scores(database, today, last_calendar_day(today))
    ]


def recommended_price(base_price: int, max_price: int, level: Level) -> int:
    """The base price and the change of docs/06, rounded to 100 roubles and kept within the limits
    of the room type (INV-1).
    """
    if level == "low":
        return base_price
    # The price in kopecks. It is a whole number, so a result exactly in the middle stays there.
    exact = base_price * PERCENT[level]
    rounded = (exact + 5_000) // 10_000 * 100
    return min(max(rounded, base_price), max_price)


def has_room_types(database: Session) -> bool:
    return database.scalar(select(RoomType.id).limit(1)) is not None


def add_room_types(database: Session, room_types: Iterable[RoomType]) -> None:
    database.add_all(room_types)
