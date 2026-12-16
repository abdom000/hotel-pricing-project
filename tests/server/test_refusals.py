"""Phase 4: the health check, one form for every refusal, and one log line for every operation
(docs/10, "Errors"; docs/11, OP-16; NFR-6).
"""

import json

import pytest

from hotel_pricing.app import create_app
from hotel_pricing.settings import Settings
from support import ADDRESS, Site, assert_refused

pytestmark = pytest.mark.phase(4)

# A table comes before the tables that it points to.
TABLES = ["notification_dates", "notifications", "decisions", "sessions", "events"]
TABLES += ["holidays", "seasons", "room_types", "users", "hotels"]


def test_health_is_ok_when_our_tables_can_be_read(tmp_path):
    answer = Site(tmp_path).visitor().get("/health")
    assert (answer.status_code, answer.json()) == (200, {"status": "ok"})


@pytest.mark.parametrize("kind", ["missing file", "empty file", "not a database", "no folder"])
def test_health_fails_without_our_tables(tmp_path, kind):
    """SQLite opens a missing file as a new, empty database and reports no problem."""
    site = Site(tmp_path)
    file = tmp_path / "other.db"
    if kind == "empty file":
        file.touch()
    if kind == "not a database":
        file.write_text("this is only text, and it is long enough to be read as a header " * 20)
    if kind == "no folder":
        file = tmp_path / "folder" / "that" / "is" / "missing.db"
    site.app = create_app(Settings(database_path=file, public_address=ADDRESS))
    assert_refused(site.visitor().get("/health"), "unavailable")


@pytest.mark.parametrize("address", ["/api/unknown", "/api/room-types/1/unknown", "/api"])
def test_an_unknown_address_is_not_found(tmp_path, address):
    assert_refused(Site(tmp_path).visitor().get(address), "not_found")


def test_a_failure_shows_no_details(tmp_path, capfd):
    """docs/10: the user sees "Something went wrong. Try again" with the request id, and the
    failure is in the log.
    """
    site = Site(tmp_path)
    visitor = site.visitor()
    assert visitor.get("/health").status_code == 200
    with site.engine.begin() as connection:
        for table in TABLES:
            connection.exec_driver_sql(f"DROP TABLE {table}")
    capfd.readouterr()
    answer = visitor.get("/health")
    assert_refused(answer, "unavailable")
    assert "hotels" not in answer.text
    assert "sqlite" not in answer.text.lower()
    assert "Something went wrong" in answer.json()["message"]
    written = "".join(capfd.readouterr())
    assert answer.json()["request_id"] in written
    assert "no such table" in written


def test_nfr_6_an_operation_writes_one_log_line(tmp_path, capfd):
    """NFR-6: "Every operation writes one log line with its name, role, result, duration and
    request id ..."
    """
    visitor = Site(tmp_path).visitor()
    capfd.readouterr()
    for _ in range(2):
        visitor.get("/health")
    lines = [json.loads(line) for line in "".join(capfd.readouterr()).splitlines()]
    assert [(line["operation"], line["role"], line["result"]) for line in lines] == [
        ("health", "none", "ok"),
        ("health", "none", "ok"),
    ]
    assert all(isinstance(line["duration_ms"], int | float) for line in lines)
    assert len({line["request_id"] for line in lines}) == 2


def test_the_request_id_of_a_refusal_is_in_the_log(tmp_path, capfd):
    visitor = Site(tmp_path).visitor()
    capfd.readouterr()
    refusal = visitor.get("/api/unknown").json()
    [line] = [json.loads(line) for line in "".join(capfd.readouterr()).splitlines()]
    assert line["request_id"] == refusal["request_id"]
    assert line["result"] == "not_found"
