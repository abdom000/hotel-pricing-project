"""The module Access: hotels, accounts and sessions (docs/09, "Modules")."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pwdlib import PasswordHash
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from hotel_pricing.database import Table

Role = Literal["manager", "administrator"]

# docs/11, "Limits"
LONGEST_EMAIL = 254
SHORTEST_PASSWORD, LONGEST_PASSWORD = 12, 128

passwords = PasswordHash.recommended()  # Argon2 (ADR-011)


class Hotel(Table):
    __tablename__ = "hotels"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


class User(Table):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str]
    password_hash: Mapped[str]
    role: Mapped[Role]
    hotel_id: Mapped[int | None]


class SignIn(Table):
    """A session (ADR-011). The name Session belongs to SQLAlchemy."""

    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    expires_at: Mapped[datetime]  # in UTC


@dataclass(frozen=True)
class Account:
    """What stays the same for one user. An administrator has no hotel."""

    email: str
    role: Role
    hotel: str | None


def stored_hotels(database: Session) -> Sequence[str]:
    return database.scalars(select(Hotel.name)).all()


def stored_accounts(database: Session) -> list[Account]:
    query = select(User.email, User.role, Hotel.name).outerjoin(Hotel, Hotel.id == User.hotel_id)
    return [Account(email, role, hotel) for email, role, hotel in database.execute(query)]


def first_hotel(database: Session) -> int | None:
    return database.scalar(select(func.min(Hotel.id)))


def add_hotels(database: Session, names: Iterable[str]) -> None:
    """Add the hotels that are new. A hotel is found by its name (docs/06, "Deleting")."""
    known = set(stored_hotels(database))
    database.add_all([Hotel(name=name) for name in names if name not in known])


def save_account(database: Session, account: Account, password: str) -> None:
    """Add a new account, or update the password of a known one. Nobody who knew only the old
    password stays signed in (docs/10, "Rules").
    """
    user = database.scalar(select(User).where(User.email == account.email))
    if user is None:
        hotel_id = database.scalar(select(Hotel.id).where(Hotel.name == account.hotel))
        new = User(email=account.email, role=account.role, hotel_id=hotel_id)
        new.password_hash = passwords.hash(password)
        database.add(new)
    elif not passwords.verify(password, user.password_hash):
        user.password_hash = passwords.hash(password)
        database.execute(delete(SignIn).where(SignIn.user_id == user.id))
