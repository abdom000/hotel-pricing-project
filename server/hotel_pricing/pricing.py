"""The module Pricing: room types and recommended prices (docs/09, "Modules")."""

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Mapped, Session, mapped_column

from hotel_pricing.database import Table
from hotel_pricing.demand import Level


class RoomType(Table):
    __tablename__ = "room_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    hotel_id: Mapped[int]
    name: Mapped[str]
    base_price: Mapped[int]
    max_price: Mapped[int]


def recommended_price(base_price: int, max_price: int, level: Level) -> int:
    raise NotImplementedError("phase 3: the recommended price")


def has_room_types(database: Session) -> bool:
    return database.scalar(select(RoomType.id).limit(1)) is not None


def add_room_types(database: Session, room_types: Iterable[RoomType]) -> None:
    database.add_all(room_types)
