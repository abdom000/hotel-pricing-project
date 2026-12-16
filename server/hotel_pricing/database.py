"""The SQLite file (ADR-007)."""

from pathlib import Path

from sqlalchemy import Engine


def open_database(file: Path) -> Engine:
    raise NotImplementedError("phase 1: the database")


def update_tables(engine: Engine) -> None:
    raise NotImplementedError("phase 1: the database")
