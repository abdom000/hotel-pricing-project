"""The module Pricing: room types and recommended prices (docs/09, "Modules")."""

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Mapped, Session, mapped_column

from hotel_pricing.database import Table
from hotel_pricing.demand import Level

# docs/06, "Recommended price": how many percent of the base price
PERCENT: dict[Level, int] = {"low": 100, "medium": 117, "high": 133}


class RoomType(Table):
    __tablename__ = "room_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    hotel_id: Mapped[int]
    name: Mapped[str]
    base_price: Mapped[int]
    max_price: Mapped[int]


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
