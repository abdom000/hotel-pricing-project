"""The SQLite file (ADR-007): how it is opened, and how its tables are created."""

from pathlib import Path
from typing import Any

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, Connection, Engine, create_engine, event, inspect
from sqlalchemy.orm import DeclarativeBase


class Table(DeclarativeBase):
    """The parent of one class for every table that the server uses. Each class is in the module
    that owns the table (docs/09, "Modules").

    The classes name only the columns. The rules are in migrations/versions/, because the database
    itself checks them.
    """


class NotReadyError(Exception):
    """Another command has to run first. The text names it."""


def open_database(file: Path) -> Engine:
    # The text of an error must not contain the values of a row (docs/10, "Rules").
    engine = create_engine(URL.create("sqlite", database=str(file)), hide_parameters=True)

    @event.listens_for(engine, "connect")
    def check_relations(connection: Any, _: object) -> None:
        # SQLite forgets this for every new connection.
        connection.execute("PRAGMA foreign_keys = ON")

    @event.listens_for(engine, "begin")
    def begin(connection: Connection) -> None:
        # Python itself would wait until the first change of a row. Creating a table would not count
        # as one, so an update that fails would leave half of the tables behind.
        #
        # IMMEDIATE means that only one program at a time works with the file, and another one waits
        # up to five seconds for its turn. Without it, SQLite refuses a change at once when another
        # program, such as the setup command, has begun to change something in the meantime.
        connection.exec_driver_sql("BEGIN IMMEDIATE")

    return engine


def update_tables(engine: Engine) -> None:
    """Create the tables, or bring them up to date. When one step fails, nothing changes."""
    migrations = Config()
    migrations.set_main_option("script_location", "hotel_pricing:migrations")
    with engine.begin() as connection:
        migrations.attributes["connection"] = connection
        command.upgrade(migrations, "head")


def check_tables(engine: Engine) -> None:
    if not inspect(engine).has_table("hotels"):
        raise NotReadyError("The database has no tables yet. Run the command migrate first.")
