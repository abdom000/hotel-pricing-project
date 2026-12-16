"""Phase 7: nobody gets data that is not theirs (FR-1, FR-2; docs/10, "Who may do what").

The tests go through all operations that the server really has and compare them with docs/11. A new
operation is included without changing this file, and it fails here when it has no check.
"""

import re
from datetime import timedelta

import pytest

from support import PROJECT, Site, assert_refused, operations, rows

pytestmark = pytest.mark.phase(7)

ANNA, BORIS, OLGA = "anna@example.test", "boris@example.test", "olga@example.test"
CONTRACTS = (PROJECT / "docs" / "11-contracts.md").read_text()
FIRST_SLICE = {"sign_in", "sign_out", "list_room_types", "get_calendar", "health", "get_session"}


def contracts():
    """Name of the operation -> who may use it, and its request: both as written in docs/11."""
    who = re.findall(r"^\| (OP-\d+) \| `(\w+)` \| ([^|]+) \|", CONTRACTS, re.MULTILINE)
    requests = dict(re.findall(r"^\| (OP-\d+) \| (`[A-Z]+ /[^|]*) \|$", CONTRACTS, re.MULTILINE))
    return {
        name: (people.lower().split(", "), re.findall(r"`([A-Z]+) (\S+)`", requests[number]))
        for number, name, people in who
    }


def two_hotels(folder):
    """Anna manages Hotel A with room type 1, Boris manages Hotel B, Olga is the administrator."""
    site = Site(folder)
    hotel_a, hotel_b = site.add_hotel("Hotel A"), site.add_hotel("Hotel B")
    site.add_user(ANNA, hotel_a)
    site.add_user(BORIS, hotel_b)
    site.add_user(OLGA, None)
    site.room_type = site.add_room_type(hotel_a, "Secret suite", base=4321, maximum=8765)
    site.other_room_type = site.add_room_type(hotel_b, "Standard")
    return site


def send(browser, method, path, room_type):
    address = path.format(id=room_type, date="2027-01-01")
    body = {} if method in ("POST", "PUT", "PATCH") else None
    return browser.request(method, address, json=body)


def test_the_server_has_the_operations_of_docs_11(tmp_path):
    """Without this test, a server without operations would pass the others."""
    described = contracts()
    found = operations(two_hotels(tmp_path).app)
    assert {name for name, _, _ in found} >= FIRST_SLICE
    for name, method, path in found:
        assert name in described, f"{name} is not described in docs/11"
        assert (method, path) in described[name][1], f"docs/11 gives {name} another address"


def test_fr_1_every_operation_is_refused_without_a_session(tmp_path):
    """FR-1: "Every operation except sign-in and the health check is refused without a session, and
    the refusal contains no hotel data."
    """
    site = two_hotels(tmp_path)
    tested = set()
    for name, method, path in operations(site.app):
        if name in ("sign_in", "health"):
            continue
        for cookie in ({}, {"Cookie": "session=invented; __Host-session=invented"}):
            visitor = site.visitor()
            visitor.headers.update(cookie)
            answer = send(visitor, method, path, site.room_type)
            assert_refused(answer, "not_signed_in")
            for secret in ("Hotel A", "Secret suite", "4321", "8765", ANNA):
                assert secret not in answer.text
        tested.add(name)
    assert tested >= FIRST_SLICE - {"sign_in", "health"}


def test_every_operation_is_refused_for_the_wrong_role(tmp_path):
    """docs/10, "Wrong role": the server refuses with "not allowed" and changes nothing."""
    site = two_hotels(tmp_path)
    described = contracts()
    tested = set()
    for name, method, path in operations(site.app):
        people = described[name][0]
        if people == ["everyone"]:
            continue
        for email, role in ((ANNA, "manager"), (OLGA, "administrator")):
            answer = send(site.signed_in(email), method, path, site.room_type)
            if role in people:
                assert answer.status_code not in (401, 403), f"{name} refused the {role}"
            else:
                assert_refused(answer, "not_allowed")
                tested.add(name)
    assert tested >= {"list_room_types", "get_calendar"}


def test_fr_2_another_hotel_looks_like_an_unknown_id(tmp_path):
    """FR-2: "A manager who asks for another hotel's room type, day or notification by its id gets
    'not found', and nothing changes."
    """
    site = two_hotels(tmp_path)
    tested = set()
    for name, method, path in operations(site.app):
        if "{id}" not in path:
            continue
        own = send(site.signed_in(ANNA), method, path, site.room_type)
        assert own.status_code not in (401, 403, 404), f"{name} refused the own manager"
        before = [rows(site.engine, table) for table in ("room_types", "decisions")]
        boris = site.signed_in(BORIS)
        foreign = send(boris, method, path, site.room_type)
        unknown = send(boris, method, path, 999_999)
        assert_refused(foreign, "not_found")
        assert foreign.json() | {"request_id": ""} == unknown.json() | {"request_id": ""}
        assert [rows(site.engine, table) for table in ("room_types", "decisions")] == before
        tested.add(name)
    assert tested >= {"get_calendar"}


def test_a_manager_sees_only_the_room_types_of_the_own_hotel(tmp_path):
    site = two_hotels(tmp_path)
    for email, name in ((ANNA, "Secret suite"), (BORIS, "Standard")):
        found = site.signed_in(email).get("/api/room-types").json()
        assert [room_type["name"] for room_type in found] == [name]
    assert (
        site.signed_in(BORIS).get(f"/api/room-types/{site.other_room_type}/calendar").status_code
        == 200
    )


@pytest.mark.parametrize("origin", [None, "null", "https://evil.example"])
def test_every_change_must_come_from_our_own_address(tmp_path, origin):
    """docs/10, "Other websites". A GET request never changes anything (docs/11)."""
    site = two_hotels(tmp_path)
    tested = set()
    for name, method, path in operations(site.app):
        if method == "GET":
            continue
        browser = site.signed_in(ANNA)
        before = rows(site.engine, "sessions")
        del browser.headers["Origin"]
        if origin:
            browser.headers["Origin"] = origin
        assert_refused(send(browser, method, path, site.room_type), "not_allowed")
        assert rows(site.engine, "sessions") == before
        tested.add(name)
    assert tested >= {"sign_in", "sign_out"}


@pytest.mark.parametrize("address", ["/docs", "/redoc", "/openapi.json"])
def test_the_pages_of_fastapi_are_switched_off(tmp_path, address):
    """docs/10, "Rules". They would show every operation to everyone."""
    assert_refused(two_hotels(tmp_path).visitor().get(address), "not_found")


@pytest.mark.parametrize("ended_by", ["time", "sign-out"])
@pytest.mark.parametrize("email", [ANNA, OLGA], ids=["manager", "administrator"])
def test_fr_1_every_operation_is_refused_after_the_session_has_ended(tmp_path, email, ended_by):
    """The browser forgets the cookie, but somebody may have copied it before."""
    site = two_hotels(tmp_path)
    browser = site.signed_in(email)
    thief = site.visitor()
    thief.headers["Cookie"] = f"__Host-session={browser.cookies['__Host-session']}"
    assert thief.get("/api/session").status_code == 200
    if ended_by == "time":
        site.now += timedelta(hours=12)
    else:
        browser.delete("/api/session")
    for name, method, path in operations(site.app):
        if name not in ("sign_in", "health"):
            assert_refused(send(thief, method, path, site.room_type), "not_signed_in")


def test_reading_changes_nothing(tmp_path):
    """docs/11: "A `GET` request never changes anything." Only for this reason the server accepts
    it without our own address in the Origin header.
    """
    site = two_hotels(tmp_path)
    browsers = [site.signed_in(email) for email in (ANNA, BORIS, OLGA)]
    before = site.file.read_bytes()
    for _, method, path in operations(site.app):
        if method == "GET":
            for browser in browsers:
                send(browser, method, path, site.room_type)
    assert site.file.read_bytes() == before
