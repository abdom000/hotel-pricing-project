"""The module Events: announcements and the events made from them (docs/09, "Modules")."""

import datetime as dt
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal, cast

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


@dataclass(frozen=True)
class ConfirmedEvent:
    """What Demand needs to know about an event. The database makes sure that nothing is missing."""

    start_date: dt.date
    end_date: dt.date
    impact: Impact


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


def confirmed_events(
    database: Session, first_day: dt.date, last_day: dt.date
) -> list[ConfirmedEvent]:
    """The events that take place on at least one of these days. Drafts and rejected events never
    leave this module (INV-3).
    """
    query = select(Event.start_date, Event.end_date, Event.impact).where(
        Event.status == "confirmed", Event.start_date <= last_day, Event.end_date >= first_day
    )
    # The columns may be empty, but the database refuses a confirmed event without these values.
    rows = cast(list[tuple[dt.date, dt.date, Impact]], database.execute(query).all())
    return [ConfirmedEvent(*row) for row in rows]
