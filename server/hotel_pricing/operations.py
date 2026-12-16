"""The operations of docs/11. Each function has the name of its operation."""

from collections.abc import Iterator
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, StringConstraints
from sqlalchemy.orm import Session

from hotel_pricing import access
from hotel_pricing.access import Role, User
from hotel_pricing.guard import GuardedOperation
from hotel_pricing.refusals import RefusedError

COOKIE = "__Host-session"  # ADR-013

operations = APIRouter(route_class=GuardedOperation)


def open_session(request: Request) -> Iterator[Session]:
    """One transaction for the whole operation: all of its changes are stored, or none."""
    with Session(request.app.state.engine) as database, database.begin():
        yield database


def read_clock(request: Request) -> datetime:
    now: datetime = request.app.state.now()
    return now


# "function" means that the changes are stored before the answer is sent. Usually FastAPI sends the
# answer first, and then a change that cannot be stored would look like a success.
#
# SQLite makes one change at a time, so the operations take turns here. If they waited inside the
# database, many at once would use up all threads of the server, and nobody would get an answer.
Database = Annotated[Session, Depends(open_session, scope="function", max_concurrency=1)]
Now = Annotated[datetime, Depends(read_clock)]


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


def check_session(database: Database, now: Now, request: Request) -> User:
    """Every operation that is not for everyone needs this user (docs/10, "Who may do what")."""
    user = access.signed_in_user(database, request.cookies.get(COOKIE, ""), now)
    if user is None:
        raise RefusedError("not_signed_in")
    request.state.role = user.role
    return user


# One password at a time, because each check needs about 64 MB of memory (docs/10, "Rules"). The
# others wait without blocking anybody else.
UserWithPassword = Annotated[User, Depends(check_password, max_concurrency=1)]
SignedInUser = Annotated[User, Depends(check_session)]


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
    response.set_cookie(
        COOKIE,
        access.start_session(database, user, now),
        max_age=int(access.SESSION_LENGTH.total_seconds()),
        secure=True,
        httponly=True,
        samesite="lax",
    )
    return SessionRole(role=user.role)


@operations.delete("/api/session", status_code=204)
def sign_out(user: SignedInUser, database: Database, request: Request, response: Response) -> None:
    """OP-2. The key stops working on the server. Removing the cookie alone would not be enough."""
    access.end_session(database, request.cookies[COOKIE])
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="lax")


@operations.get("/api/session")
def get_session(user: SignedInUser) -> SessionRole:
    """OP-17."""
    return SessionRole(role=user.role)
