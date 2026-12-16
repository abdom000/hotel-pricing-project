"""Helpers for the server tests. They contain no rule of the application."""

import os
import secrets
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import FastAPI
from fastapi.routing import APIRoute, iter_route_contexts
from fastapi.testclient import TestClient
from httpx2 import Response
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy import Engine, text

from hotel_pricing.app import create_app
from hotel_pricing.database import open_database, update_tables
from hotel_pricing.settings import Settings

PROJECT = Path(__file__).parents[2]
ADDRESS = "https://hotel.example"
NOON = datetime(2026, 12, 16, 9, 0, tzinfo=UTC)  # 12:00 on 16 December in Kazan
PASSWORD = secrets.token_urlsafe(16)

templates: list[bytes] = []  # the empty database, made once for all tests


def new_database(folder: Path) -> Engine:
    """An empty database. Its tables always come from the migration, never from anywhere else."""
    if not templates:
        template = folder / "template.db"
        engine = open_database(template)
        update_tables(engine)
        engine.dispose()
        templates.append(template.read_bytes())
    file = folder / f"hotel-{uuid4().hex}.db"
    file.write_bytes(templates[0])
    return open_database(file)


def add(engine: Engine, table: str, **row: Any) -> int:
    """Store one row directly, past every rule that only the server checks."""
    columns, values = ", ".join(row), ", ".join(f":{column}" for column in row)
    with engine.begin() as connection:
        result = connection.execute(text(f"INSERT INTO {table} ({columns}) VALUES ({values})"), row)
        return result.lastrowid


def rows(engine: Engine, table: str) -> list[tuple[Any, ...]]:
    with engine.connect() as connection:
        return sorted(tuple(row) for row in connection.execute(text(f"SELECT * FROM {table}")))


def command(*arguments: str, folder: Path, **settings: str) -> subprocess.CompletedProcess[str]:
    """Run "python -m hotel_pricing ..." with exactly these settings and no others."""
    return subprocess.run(
        [sys.executable, "-m", "hotel_pricing", *arguments],
        cwd=folder,
        env=environment(settings),
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )


def environment(settings: dict[str, str]) -> dict[str, str]:
    return {"PATH": os.environ["PATH"], "PYTHONPATH": str(PROJECT / "server"), **settings}


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@contextmanager
def running_server(folder: Path, port: int, log: Path, **settings: str) -> Iterator[None]:
    """The real server as its own program. Everything it prints goes to the log file."""
    with log.open("a") as output:
        server = subprocess.Popen(
            [sys.executable, "-m", "hotel_pricing", "serve", "--port", str(port)],
            cwd=folder,
            env=environment(settings),
            stdout=output,
            stderr=subprocess.STDOUT,
        )
        try:
            wait_until_it_listens(server, port, log)
            yield
        finally:
            server.terminate()
            server.wait(timeout=10)


def wait_until_it_listens(server: subprocess.Popen[bytes], port: int, log: Path) -> None:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        assert server.poll() is None, f"the server stopped by itself: {log.read_text()}"
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.05)
    raise AssertionError(f"the server does not listen after 10 seconds: {log.read_text()}")


class Site:
    """The whole server with its own database, and a clock that the test can move."""

    def __init__(self, folder: Path) -> None:
        self.engine = new_database(folder)
        self.file = Path(str(self.engine.url.database))
        self.now = NOON
        settings = Settings(database_path=self.file, public_address=ADDRESS)
        self.app = create_app(settings, now=lambda: self.now)
        # A cheap hash makes the tests fast. The real cost is tested in test_sign_in.py.
        cheap = Argon2Hasher(time_cost=1, memory_cost=8, parallelism=1)
        self.password_hash = cheap.hash(PASSWORD)

    def add_hotel(self, name: str) -> int:
        return add(self.engine, "hotels", name=name)

    def add_user(self, email: str, hotel_id: int | None) -> str:
        """A manager of this hotel, or an administrator when there is no hotel."""
        role = "administrator" if hotel_id is None else "manager"
        row = {"email": email, "role": role, "hotel_id": hotel_id}
        add(self.engine, "users", password_hash=self.password_hash, **row)
        return email

    def add_room_type(
        self, hotel_id: int, name: str = "Standard", base: int = 3000, maximum: int = 5000
    ) -> int:
        row = {"hotel_id": hotel_id, "name": name, "base_price": base, "max_price": maximum}
        return add(self.engine, "room_types", **row)

    def visitor(self) -> TestClient:
        """A browser that shows our website and is not signed in."""
        return TestClient(
            self.app,
            base_url=ADDRESS,
            headers={"Origin": ADDRESS},
            raise_server_exceptions=False,
        )

    def signed_in(self, email: str) -> TestClient:
        browser = self.visitor()
        answer = sign_in(browser, email)
        assert answer.status_code == 200, f"sign_in answered {answer.status_code}: {answer.text}"
        return browser


def operations(app: FastAPI) -> list[tuple[str, str, str]]:
    """Every request that the server accepts: name of the operation, method and address. The list
    is complete: an address of another kind would be open to everyone, so it is an error here.
    """
    found = []
    for route in iter_route_contexts(app.routes):
        assert isinstance(route.original_route, APIRoute), f"{route.path} is not an operation"
        found += [(route.name, method, route.path) for method in sorted(route.methods)]
    return found


def sign_in(browser: TestClient, email: str, password: str = PASSWORD) -> Response:
    return browser.post("/api/session", json={"email": email, "password": password})


def assert_refused(answer: Response, code: str, *fields: str) -> None:
    """Every refusal has the form of docs/11, and the status that docs/11 gives to its code."""
    statuses = {
        "wrong_credentials": 401,
        "not_signed_in": 401,
        "not_allowed": 403,
        "not_found": 404,
        "conflict": 409,
        "invalid_input": 422,
        "unavailable": 503,
    }
    refusal = answer.json()
    assert (refusal.get("code"), answer.status_code) == (code, statuses[code]), answer.text
    assert refusal.keys() == {"code", "message", "request_id", "fields"}
    assert refusal["message"]
    assert refusal["request_id"]
    assert [field["name"] for field in refusal["fields"]] == list(fields)
    assert all(field["message"] for field in refusal["fields"])
