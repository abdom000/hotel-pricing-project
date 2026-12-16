"""The module Events: announcements and the events made from them (docs/09, "Modules")."""

import datetime as dt
from collections.abc import Iterable
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Mapped, Session, mapped_column

from hotel_pricing.database import Table

Impact = Literal["small", "medium", "large"]
Status = Literal["draft", "confirmed", "rejected"]


class Event(Table):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    announcement_text: Mapped[str]
    name: Mapped[str | None]
    name_key: Mapped[str | None]
    start_date: Mapped[dt.date | None]
    end_date: Mapped[dt.date | None]
    city: Mapped[str | None]
    venue: Mapped[str | None]
    description: Mapped[str | None]
    impact: Mapped[Impact | None]
    status: Mapped[Status]


def key_of(name: str) -> str:
    """The same for two spellings of one name: capital letters and extra spaces make no difference
    (docs/06, "Invariants").
    """
    return " ".join(name.split()).casefold()


def has_events(database: Session) -> bool:
    return database.scalar(select(Event.id).limit(1)) is not None


def add_events(database: Session, events: Iterable[Event]) -> None:
    for event in events:
        event.name_key = key_of(event.name) if event.name else None
        database.add(event)
