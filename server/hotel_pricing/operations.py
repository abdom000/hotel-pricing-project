"""The operations of docs/11. Each function has the name of its operation."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from hotel_pricing import access

operations = APIRouter()


def open_session(request: Request) -> Iterator[Session]:
    """One transaction for the whole operation: all of its changes are stored, or none."""
    with Session(request.app.state.engine) as database, database.begin():
        yield database


# "function" means that the changes are stored before the answer is sent. Usually FastAPI sends the
# answer first, and then a change that cannot be stored would look like a success.
Database = Annotated[Session, Depends(open_session, scope="function")]


@operations.get("/health")
def health(database: Database) -> dict[str, str]:
    """OP-16. SQLite opens a missing file as an empty database, so a table has to be read."""
    access.first_hotel(database)
    return {"status": "ok"}
