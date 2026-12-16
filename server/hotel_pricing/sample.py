"""The sample command: invented room types and events for trying the website (docs/11,
"Commands").
"""

import datetime as dt
from typing import Literal

from sqlalchemy.orm import Session

from hotel_pricing import access, events, pricing
from hotel_pricing.database import NotReadyError
from hotel_pricing.events import Event, Impact
from hotel_pricing.pricing import RoomType

Size = Literal["small", "large"]

# Name, base price, maximum price. The last name has 60 characters, the most that is allowed. On a
# High day its price reaches the maximum.
ROOM_TYPES = [
    ("Standard", 3000, 5000),
    ("Comfort with a view of the river", 4200, 6500),
    ("Family suite with two bedrooms, a kitchen and a wide balcony", 6000, 7500),
]

# Days until the event starts, days that it lasts, name, venue, impact
EVENTS: list[tuple[int, int, str, str, Impact]] = [
    (4, 2, "Regional Chess Open", "Sports hall", "small"),
    (13, 3, "Machine Learning Conference", "University", "medium"),
    (27, 1, "Evening of Folk Music", "Concert hall", "small"),
    (41, 4, "Building Materials Exhibition", "Exhibition centre", "medium"),
    (58, 2, "Student Programming Contest", "University", "small"),
    (73, 3, "Street Food Festival", "Embankment", "large"),
    (90, 1, "City Half Marathon", "City centre", "medium"),
    (104, 5, "Medical Congress", "Exhibition centre", "large"),
    (106, 1, "Young Doctors Forum", "University", "medium"),
    (121, 2, "Book Fair", "City library", "small"),
    (139, 3, "Figure Skating Cup", "Ice arena", "medium"),
    (156, 2, "Jazz Weekend", "Open-air stage", "medium"),
    (178, 4, "International Swimming Cup", "Swimming pool", "large"),
    (201, 1, "Museum Night", "City museum", "small"),
    (224, 3, "Theatre Festival", "Drama theatre", "medium"),
    (251, 2, "Robotics Championship", "Exhibition centre", "medium"),
    (289, 3, "Tourism Fair", "Exhibition centre", "small"),
    (330, 2, "Student Games", "Stadium", "large"),
]


def add_sample(database: Session, size: Size, today: dt.date) -> str:
    """Fill the first hotel. The other hotels stay empty, so that both cases can be seen."""
    hotel = access.first_hotel(database)
    if hotel is None:
        raise NotReadyError("There is no hotel yet. Run the command setup first.")
    if pricing.has_room_types(database) or events.has_events(database):
        return "Nothing was added, because the database already has room types or events."
    rooms, new_events = small_sample(hotel, today)
    if size == "large":
        more_rooms, more_events = large_addition(hotel, today)
        rooms, new_events = rooms + more_rooms, new_events + more_events
    pricing.add_room_types(database, rooms)
    events.add_events(database, new_events)
    return f"Added {len(rooms)} room types and {len(new_events)} events. All of them are invented."


def small_sample(hotel: int, today: dt.date) -> tuple[list[RoomType], list[Event]]:
    draft = Event(
        announcement_text="A new jazz club opens soon. The date will follow.",
        name="Opening of a jazz club",
        status="draft",
    )
    rejected = Event(announcement_text="Winter tyres are cheaper this week.", status="rejected")
    confirmed = [confirmed_event(today, *event) for event in EVENTS]
    return [room_type(hotel, *room) for room in ROOM_TYPES], [*confirmed, draft, rejected]


def large_addition(hotel: int, today: dt.date) -> tuple[list[RoomType], list[Event]]:
    """Together with the small sample: the numbers of NFR-1 and the longest values of docs/11,
    "Limits".
    """
    rooms = [(f"Room type {n}", 2500 + 500 * n, 4000 + 700 * n) for n in range(1, 7)]
    rooms.append(("Presidential suite", 1_000_000, 1_000_000))
    impacts: list[Impact] = ["small", "small", "medium", "small", "large"]
    confirmed = [
        # 37 and 360 have no common factor, so the events are spread over the whole year.
        (37 * n % 360, 1 + n % 3, f"Sample event {n}", "Exhibition centre", impacts[n % 5])
        for n in range(1, 301 - len(EVENTS))
    ]
    longest = Event(
        announcement_text=long_text(10_000),
        name=long_text(200),
        city=long_text(200),
        venue=long_text(200),
        description=long_text(2_000),
        status="draft",
    )
    return (
        [room_type(hotel, *room) for room in rooms],
        [*(confirmed_event(today, *event) for event in confirmed), longest],
    )


def room_type(hotel: int, name: str, base_price: int, max_price: int) -> RoomType:
    return RoomType(hotel_id=hotel, name=name, base_price=base_price, max_price=max_price)


def confirmed_event(
    today: dt.date, starts_in: int, days: int, name: str, venue: str, impact: Impact
) -> Event:
    start = today + dt.timedelta(days=starts_in)
    end = start + dt.timedelta(days=days - 1)
    return Event(
        announcement_text=f"{name}. {venue}, Kazan. From {start} to {end}.",
        name=name,
        start_date=start,
        end_date=end,
        city="Kazan",
        venue=venue,
        impact=impact,
        status="confirmed",
    )


def long_text(length: int) -> str:
    return ("This invented text is as long as the limit allows. " * 200)[:length]
