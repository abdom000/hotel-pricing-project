"""The operations of docs/11. Each function has the name of its operation."""

from collections.abc import Iterator
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request, Response
from pydantic import BaseModel, StringConstraints
from sqlalchemy.orm import Session

from hotel_pricing import access, pricing
from hotel_pricing.access import Role, User
from hotel_pricing.clock import kazan_date
from hotel_pricing.guard import GuardedOperation
from hotel_pricing.pricing import CalendarDay
from hotel_pricing.refusals import Refusal, RefusedError

COOKIE = "__Host-session"  # ADR-013

operations = APIRouter(
    route_class=GuardedOperation,
    # For the types of the screens (description.py): the names of docs/11, and how a refusal looks.
    generate_unique_id_function=lambda route: route.name,
    responses={"default": {"model": Refusal}},
)


def open_session(request: Request) -> Iterator[Session]:
    """One transaction for the whole operation: all of its changes are stored, or none."""
    with Session(request.app.state.engine) as database, database.begin():
        yield database


def read_clock(request: Request) -> datetime:
    now: datetime = request.app.state.now()
    return now


def read_session_key(request: Request) -> str:
    """The key in our cookie, or an empty text. The name has to be exactly ours.

    `request.cookies` must not be used for this. It removes strange spaces before a name, and
    with such a space another website could put its own cookie in the place of ours (ADR-013).
    """
    for header in request.headers.getlist("cookie"):
        for cookie in header.split(";"):
            name, _, value = cookie.strip(" ").partition("=")
            if name == COOKIE:
                return value
    return ""


# "function" means that the changes are stored before the answer is sent. Usually FastAPI sends the
# answer first, and then a change that cannot be stored would look like a success.
#
# SQLite makes one change at a time, so the operations take turns here. If they waited inside the
# database, many at once would use up all threads of the server, and nobody would get an answer.
Database = Annotated[Session, Depends(open_session, scope="function", max_concurrency=1)]
Now = Annotated[datetime, Depends(read_clock)]
SessionKey = Annotated[str, Depends(read_session_key)]


class Credentials(BaseModel):
    email: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=access.LONGEST_EMAIL),
    ]
    password: Annotated[str, StringConstraints(min_length=1, max_length=access.LONGEST_PASSWORD)]


class SessionRole(BaseModel):
    """The answer of OP-1 and OP-17."""

    role: Role


def check_password(credentials: Credentials, request: Request) -> User:
    engine = request.app.state.engine
    user = access.user_with_password(engine, credentials.email, credentials.password)
    if user is None:
        raise RefusedError("wrong_credentials")
    request.state.role = user.role
    return user


def check_session(database: Database, now: Now, key: SessionKey, request: Request) -> User:
    """Every operation that is not for everyone needs this user (docs/10, "Who may do what")."""
    user = access.signed_in_user(database, key, now)
    if user is None:
        raise RefusedError("not_signed_in")
    request.state.role = user.role
    return user


# One password at a time, because each check needs about 64 MB of memory (docs/10, "Rules"). The
# others wait without blocking anybody else.
UserWithPassword = Annotated[User, Depends(check_password, max_concurrency=1)]
SignedInUser = Annotated[User, Depends(check_session)]


def check_manager(user: SignedInUser) -> int:
    """The hotel of the manager. An administrator has none (docs/schema-draft.md, "users")."""
    if user.hotel_id is None:
        raise RefusedError("not_allowed")
    return user.hotel_id


# An operation for managers gets the number of their hotel from here, and from nowhere else.
OwnHotel = Annotated[int, Depends(check_manager)]
# SQLite cannot store a larger number, so no room type has one.
RoomTypeId = Annotated[int, Path(alias="id", ge=1, le=2**63 - 1)]


class RoomTypeAnswer(BaseModel):
    """One room type of OP-3 (docs/11, "Answers")."""

    id: int
    name: str
    base_price: int
    max_price: int


@operations.get("/health")
def health(database: Database) -> dict[str, str]:
    """OP-16. SQLite opens a missing file as an empty database, so a table has to be read."""
    access.first_hotel(database)
    return {"status": "ok"}


@operations.post("/api/session")
def sign_in(
    user: UserWithPassword, database: Database, now: Now, response: Response
) -> SessionRole:
    """OP-1."""
    key = access.start_session(database, user, now)
    if key is None:
        raise RefusedError("wrong_credentials")
    response.set_cookie(
        COOKIE,
        key,
        max_age=int(access.SESSION_LENGTH.total_seconds()),
        secure=True,
        httponly=True,
        samesite="lax",
    )
    return SessionRole(role=user.role)


@operations.delete("/api/session", status_code=204)
def sign_out(user: SignedInUser, database: Database, key: SessionKey, response: Response) -> None:
    """OP-2. The key stops working on the server. Removing the cookie alone would not be enough."""
    access.end_session(database, key)
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="lax")


@operations.get("/api/session")
def get_session(user: SignedInUser) -> SessionRole:
    """OP-17."""
    return SessionRole(role=user.role)


@operations.get("/api/room-types")
def list_room_types(hotel: OwnHotel, database: Database) -> list[RoomTypeAnswer]:
    """OP-3."""
    return [
        RoomTypeAnswer(
            id=room_type.id,
            name=room_type.name,
            base_price=room_type.base_price,
            max_price=room_type.max_price,
        )
        for room_type in pricing.room_types_of(database, hotel)
    ]


@operations.get("/api/room-types/{id}/calendar")
def get_calendar(
    room_type_id: RoomTypeId, hotel: OwnHotel, database: Database, now: Now
) -> list[CalendarDay]:
    """OP-5."""
    room_type = pricing.room_type_of(database, hotel, room_type_id)
    if room_type is None:
        raise RefusedError("not_found")
    return pricing.calendar(database, room_type, kazan_date(now))
