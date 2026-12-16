"""Phase 2: the sample data for trying the website, and what survives a new start (NFR-7)."""

import secrets
from datetime import UTC, date, datetime, timedelta
from functools import cached_property

import pytest
from sqlalchemy import text

from support import PROJECT, add, command, free_port, new_database, rows, running_server

pytestmark = pytest.mark.phase(2)


class Website:
    """Runs commands on one database, with the setup files of the tests."""

    def __init__(self, folder):
        self.folder = folder

    @cached_property
    def engine(self):
        return new_database(self.folder)

    @cached_property
    def settings(self):
        return {
            "DATABASE_PATH": str(self.engine.url.database),
            "PUBLIC_ADDRESS": "https://hotel.example",
            "PASSWORD_MANAGER_ONE": secrets.token_urlsafe(16),
            "PASSWORD_MANAGER_TWO": secrets.token_urlsafe(16),
            "PASSWORD_ADMINISTRATOR": secrets.token_urlsafe(16),
        }

    def __call__(self, *arguments):
        if arguments == ("setup",):
            arguments = ("setup", "--data", str(PROJECT / "tests" / "data"))
        return command(*arguments, folder=self.folder, **self.settings)


@pytest.fixture
def website(tmp_path):
    return Website(tmp_path)


def query(engine, sql):
    with engine.connect() as connection:
        return [tuple(row) for row in connection.execute(text(sql))]


def test_the_sample_data_contains_every_case(website):
    """One hotel with room types and one without, the longest name, and every status of an event."""
    assert website("setup").returncode == 0
    result = website("sample", "small")
    assert result.returncode == 0, result.stderr
    rooms = query(website.engine, "SELECT hotel_id, length(name) FROM room_types ORDER BY id")
    assert len(rooms) == 3
    assert len({hotel for hotel, _ in rooms}) == 1
    assert max(length for _, length in rooms) == 60
    assert len(rows(website.engine, "hotels")) == 2
    statuses = dict(query(website.engine, "SELECT status, count(*) FROM events GROUP BY status"))
    assert statuses.keys() == {"draft", "confirmed", "rejected"}
    assert 15 <= sum(statuses.values()) <= 25


def test_running_the_sample_command_twice_adds_nothing(website):
    website("setup")
    website("sample", "small")
    before = [rows(website.engine, table) for table in ("room_types", "events")]
    assert website("sample", "small").returncode == 0
    assert [rows(website.engine, table) for table in ("room_types", "events")] == before


@pytest.mark.parametrize("table", ["room_types", "events"])
def test_the_sample_command_does_not_touch_real_data(website, table):
    website("setup")
    if table == "room_types":
        add(website.engine, table, hotel_id=1, name="Real", base_price=3000, max_price=5000)
    else:
        add(website.engine, table, announcement_text="A real announcement")
    website("sample", "small")
    assert len(rows(website.engine, "room_types")) + len(rows(website.engine, "events")) == 1


def test_the_sample_command_needs_the_setup_command_first(website):
    result = website("sample", "small")
    assert result.returncode != 0
    assert "setup" in result.stderr
    assert "Traceback" not in result.stderr


def test_the_large_sample_is_as_large_as_nfr_1_says(website):
    """NFR-1: "With 10 room types in the hotel and 300 confirmed events ..." """
    website("setup")
    assert website("sample", "large").returncode == 0
    assert query(website.engine, "SELECT count(*) FROM room_types GROUP BY hotel_id") == [(10,)]
    statuses = dict(query(website.engine, "SELECT status, count(*) FROM events GROUP BY status"))
    assert statuses.keys() == {"draft", "confirmed", "rejected"}
    confirmed = query(
        website.engine, "SELECT start_date, end_date FROM events WHERE status = 'confirmed'"
    )
    assert len(confirmed) == 300
    today = datetime.now(UTC).date()
    for start, end in confirmed:
        assert date.fromisoformat(start) <= today + timedelta(days=365)
        assert date.fromisoformat(end) >= today - timedelta(days=1)


def test_the_large_sample_contains_the_longest_values(website):
    """docs/11, "Limits". Long values are what breaks a screen."""
    website("setup")
    website("sample", "large")
    question = "SELECT max(length(name)), max(base_price), max(max_price) FROM room_types"
    assert query(website.engine, question) == [(60, 1_000_000, 1_000_000)]
    fields = ("announcement_text", "name", "city", "venue", "description")
    longest = ", ".join(f"max(length({field}))" for field in fields)
    assert query(website.engine, f"SELECT {longest} FROM events") == [
        (10_000, 200, 200, 200, 2_000)
    ]


def test_nfr_7_a_new_start_keeps_everything(website):
    """NFR-7: "After a restart and after a new deployment, all events, room types and decisions are
    still there." Every start runs migrate, setup and serve, so this test does the same twice.
    """
    log = website.folder / "server.log"

    def start_and_stop():
        assert website("migrate").returncode == 0
        assert website("setup").returncode == 0
        with running_server(website.folder, free_port(), log, **website.settings):
            pass

    start_and_stop()
    website("sample", "small")
    [(manager,)] = query(website.engine, "SELECT min(id) FROM users WHERE role = 'manager'")
    decision = {"room_type_id": 1, "date": "2027-01-07", "decided_by": manager}
    prices = {"action": "modified", "final_price": 3200, "recommended_price": 3000}
    add(website.engine, "decisions", **decision, **prices)
    session = {"token_hash": "x", "user_id": manager, "expires_at": "2099-01-01 00:00:00"}
    add(website.engine, "sessions", **session)
    tables = ("events", "room_types", "decisions", "sessions")
    before = {table: rows(website.engine, table) for table in tables}
    assert all(before.values())
    start_and_stop()
    assert {table: rows(website.engine, table) for table in tables} == before
