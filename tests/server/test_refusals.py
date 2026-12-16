"""Phase 4: the health check, one form for every refusal, and one log line for every operation
(docs/10, "Errors"; docs/11, OP-16; NFR-6).
"""

import json

import pytest
from sqlalchemy import text

from hotel_pricing.app import create_app
from hotel_pricing.operations import Database
from hotel_pricing.settings import Settings
from support import ADDRESS, Site, assert_refused, rows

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


@pytest.mark.parametrize(
    ("method", "address"), [("GET", "/health/"), ("POST", "/health"), ("GET", "/Health")]
)
def test_only_the_exact_request_of_docs_11_is_an_operation(tmp_path, method, address):
    """docs/11: "An address that is not in this table is refused with `not_found`." """
    answer = Site(tmp_path).visitor().request(method, address, follow_redirects=False)
    assert_refused(answer, "not_found")


def log_of(output):
    [line] = [json.loads(line) for line in "".join(output).splitlines()]
    return line


def test_the_text_of_an_unexpected_error_stays_out_of_the_log(tmp_path, capfd):
    """docs/10, "Rules": logs never contain the values of a request, "also not inside the text of
    an error". Many errors of Python repeat the value that caused them.
    """
    site = Site(tmp_path)

    @site.app.get("/broken")
    def broken() -> int:
        return int("something that a user has typed")

    visitor = site.visitor()
    capfd.readouterr()
    answer = visitor.get("/broken")
    assert_refused(answer, "unavailable")
    line = log_of(capfd.readouterr())
    assert "typed" not in answer.text + str(line)
    assert (line["operation"], line["result"]) == ("broken", "unavailable")
    assert line["request_id"] == answer.json()["request_id"]
    assert line["error"] == "ValueError"
    assert "test_refusals.py" in line["places"][-1]


def test_the_log_names_our_own_code_when_the_database_fails(tmp_path, capfd):
    """The last place is inside SQLAlchemy, which does not help to find the mistake."""
    site = Site(tmp_path)
    site.app = create_app(Settings(database_path=tmp_path / "other.db", public_address=ADDRESS))
    visitor = site.visitor()
    capfd.readouterr()
    visitor.get("/health")
    line = log_of(capfd.readouterr())
    assert line["error"] == "OperationalError: no such table: hotels"
    assert any(place.startswith("operations.py:") for place in line["places"])


def test_a_change_that_cannot_be_stored_is_not_a_success(tmp_path):
    """The changes have to be stored before the answer is sent. Here SQLite checks the relation
    only at the very end, when the operation has already returned its result.
    """
    site = Site(tmp_path)

    @site.app.post("/broken")
    def broken(database: Database) -> dict[str, str]:
        database.execute(text("PRAGMA defer_foreign_keys = ON"))
        database.execute(
            text(
                "INSERT INTO room_types (hotel_id, name, base_price, max_price)"
                " VALUES (999, 'Standard', 3000, 5000)"
            )
        )
        return {"status": "ok"}

    assert_refused(site.visitor().post("/broken"), "unavailable")
    assert rows(site.engine, "room_types") == []


def test_a_failed_operation_changes_nothing(tmp_path):
    """docs/10, "Errors": a refusal stores nothing, also when the operation had already begun."""
    site = Site(tmp_path)

    @site.app.post("/broken")
    def broken(database: Database) -> None:
        database.execute(text("INSERT INTO hotels (name) VALUES ('Half finished')"))
        raise RuntimeError

    assert_refused(site.visitor().post("/broken"), "unavailable")
    assert rows(site.engine, "hotels") == []
