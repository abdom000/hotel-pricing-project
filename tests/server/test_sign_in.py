"""Phase 5: signing in and out (FR-1, ADR-011; docs/11, OP-1, OP-2, OP-17)."""

import json
import resource
import secrets
import socket
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie
from statistics import median

import pytest
from httpx2 import Client, Limits
from pwdlib import PasswordHash
from sqlalchemy import text

from support import (
    ADDRESS,
    PASSWORD,
    Site,
    assert_refused,
    free_port,
    rows,
    running_server,
    sign_in,
)

pytestmark = pytest.mark.phase(5)

ANNA = "anna@example.test"


def hotel_with_a_manager(folder):
    site = Site(folder)
    site.add_user(ANNA, site.add_hotel("Hotel A"))
    return site


def use_real_password_hashes(site):
    """Checking such a hash takes as much time and memory as on the real website."""
    real_hash = PasswordHash.recommended().hash(PASSWORD)
    with site.engine.begin() as connection:
        connection.execute(text("UPDATE users SET password_hash = :hash"), {"hash": real_hash})


def cookie_of(answer):
    [cookie] = SimpleCookie(answer.headers["set-cookie"]).values()
    return cookie


def test_the_right_password_starts_a_session_with_the_role(tmp_path):
    site = hotel_with_a_manager(tmp_path)
    site.add_user("olga@example.test", None)
    for email, role in ((ANNA, "manager"), ("olga@example.test", "administrator")):
        browser = site.visitor()
        answer = sign_in(browser, email)
        assert (answer.status_code, answer.json()) == (200, {"role": role})
        answer = browser.get("/api/session")
        assert (answer.status_code, answer.json()) == (200, {"role": role})


def test_the_cookie_is_protected(tmp_path):
    """ADR-011: HttpOnly, Secure, SameSite=Lax, 12 hours, and only for our own address."""
    cookie = cookie_of(sign_in(hotel_with_a_manager(tmp_path).visitor(), ANNA))
    assert cookie["httponly"]
    assert cookie["secure"]
    assert cookie["samesite"].lower() == "lax"
    assert cookie["path"] == "/"
    assert cookie["domain"] == ""
    assert int(cookie["max-age"]) == 12 * 60 * 60
    assert len(cookie.value) >= 43  # at least 256 random bits


def test_a_wrong_email_and_a_wrong_password_look_the_same(tmp_path):
    """docs/10: "Wrong email or password", without saying which one."""
    site = hotel_with_a_manager(tmp_path)
    attempts = [
        (ANNA, secrets.token_urlsafe(16)),
        (ANNA, PASSWORD + " "),
        (ANNA, PASSWORD.swapcase()),
        (ANNA, "short"),
        ("nobody@example.test", PASSWORD),
    ]
    refusals = []
    for email, password in attempts:
        answer = sign_in(site.visitor(), email, password)
        assert_refused(answer, "wrong_credentials")
        assert "set-cookie" not in answer.headers
        refusals.append(answer.json() | {"request_id": None})
    assert all(refusal == refusals[0] for refusal in refusals)
    assert rows(site.engine, "sessions") == []


def test_an_unknown_email_takes_as_long_as_a_wrong_password(tmp_path):
    """Otherwise the time would say which emails have an account."""
    site = hotel_with_a_manager(tmp_path)
    use_real_password_hashes(site)
    browser = site.visitor()

    def seconds(email):
        start = time.perf_counter()
        assert_refused(sign_in(browser, email, "x" * 16), "wrong_credentials")
        return time.perf_counter() - start

    known = median(seconds(ANNA) for _ in range(5))
    unknown = median(seconds("nobody@example.test") for _ in range(5))
    assert unknown > known / 2


def test_capital_letters_and_spaces_around_the_email_make_no_difference(tmp_path):
    """docs/06, "Relations"."""
    site = hotel_with_a_manager(tmp_path)
    assert sign_in(site.visitor(), "  Anna@Example.TEST ").status_code == 200


@pytest.mark.parametrize(
    ("body", "fields"),
    [
        ({}, ["email", "password"]),
        ({"email": ANNA}, ["password"]),
        ({"password": PASSWORD}, ["email"]),
        ({"email": "", "password": ""}, ["email", "password"]),
        ({"email": "   ", "password": PASSWORD}, ["email"]),
        ({"email": "x" * 243 + "@example.test", "password": PASSWORD}, ["email"]),
        ({"email": ANNA, "password": "x" * 129}, ["password"]),
        ({"email": 1, "password": ["x"]}, ["email", "password"]),
        ({"email": None, "password": None}, ["email", "password"]),
    ],
)
def test_a_missing_or_too_long_value_is_named(tmp_path, body, fields):
    """docs/11, OP-1 and "Limits"."""
    answer = hotel_with_a_manager(tmp_path).visitor().post("/api/session", json=body)
    assert_refused(answer, "invalid_input", *fields)
    assert PASSWORD not in answer.text
    assert "xxx" not in answer.text


@pytest.mark.parametrize("content", [b"", b"not json", b"[]", b'"text"', b"\xff\xfe"])
def test_a_body_that_is_not_an_object_is_refused(tmp_path, content):
    visitor = hotel_with_a_manager(tmp_path).visitor()
    answer = visitor.post(
        "/api/session", content=content, headers={"Content-Type": "application/json"}
    )
    assert answer.status_code == 422
    assert answer.json()["code"] == "invalid_input"


def test_signing_out_ends_the_session(tmp_path):
    """docs/11, "The same request sent twice": the second one is refused. The old key must stop
    working on the server, not only disappear from the browser.
    """
    site = hotel_with_a_manager(tmp_path)
    browser = site.visitor()
    key = cookie_of(sign_in(browser, ANNA))
    assert browser.delete("/api/session").status_code == 204
    assert_refused(browser.get("/api/session"), "not_signed_in")
    old_key = {"Cookie": f"{key.key}={key.value}"}
    assert_refused(site.visitor().get("/api/session", headers=old_key), "not_signed_in")
    assert_refused(site.visitor().delete("/api/session", headers=old_key), "not_signed_in")


def test_a_session_ends_after_12_hours(tmp_path):
    """ADR-011. The server has to check the time itself, because a copied cookie never expires."""
    site = hotel_with_a_manager(tmp_path)
    key = cookie_of(sign_in(site.visitor(), ANNA))
    header = {"Cookie": f"{key.key}={key.value}"}
    start = site.now
    site.now = start + timedelta(hours=12, seconds=-1)
    assert site.visitor().get("/api/session", headers=header).status_code == 200
    site.now = start + timedelta(hours=12)
    assert_refused(site.visitor().get("/api/session", headers=header), "not_signed_in")


def test_every_sign_in_has_its_own_session(tmp_path):
    """docs/11: "there are two sessions, and each one works until it ends"."""
    site = hotel_with_a_manager(tmp_path)
    phone, computer = site.signed_in(ANNA), site.signed_in(ANNA)
    phone.delete("/api/session")
    assert_refused(phone.get("/api/session"), "not_signed_in")
    assert computer.get("/api/session").status_code == 200


def test_ended_sessions_do_not_stay_in_the_database(tmp_path):
    """docs/schema-draft.md, "Deleting": a row is removed at sign-out or after it expires."""
    site = hotel_with_a_manager(tmp_path)
    site.signed_in(ANNA)
    site.now += timedelta(hours=13)
    site.signed_in(ANNA)
    assert len(rows(site.engine, "sessions")) == 1


def test_the_database_does_not_contain_the_key(tmp_path):
    """ADR-011: "a copy of the database does not let anyone in"."""
    site = hotel_with_a_manager(tmp_path)
    key = cookie_of(sign_in(site.visitor(), ANNA)).value
    files = list(site.file.parent.glob(f"{site.file.name}*"))
    assert files
    assert all(key.encode() not in file.read_bytes() for file in files)


@pytest.mark.parametrize("value", ["", "x", "x" * 43, "x" * 10_000, "' OR 1=1 --"])
def test_an_invented_key_is_refused(tmp_path, value):
    site = hotel_with_a_manager(tmp_path)
    name = cookie_of(sign_in(site.visitor(), ANNA)).key
    answer = site.visitor().get("/api/session", headers={"Cookie": f"{name}={value}"})
    assert_refused(answer, "not_signed_in")


@pytest.mark.parametrize(
    "origin", [None, "https://evil.example", "http://hotel.example", ADDRESS + ".evil.example"]
)
def test_another_website_can_neither_sign_in_nor_sign_out(tmp_path, origin):
    """docs/10, "Rules": a change must name our own address in its Origin header."""
    site = hotel_with_a_manager(tmp_path)
    browser = site.signed_in(ANNA)
    del browser.headers["Origin"]
    if origin:
        browser.headers["Origin"] = origin
    assert_refused(sign_in(browser, ANNA), "not_allowed")
    assert_refused(browser.delete("/api/session"), "not_allowed")
    assert len(rows(site.engine, "sessions")) == 1
    assert browser.get("/api/session").status_code == 200  # reading needs no Origin


def test_many_sign_ins_at_once_stop_nobody_else(tmp_path):
    """ADR-011: one check of a password needs about 64 MB of memory, and the server has 512 MB. So
    the sign-ins have to wait for each other, but nobody else may wait for them.
    """
    site = hotel_with_a_manager(tmp_path)
    use_real_password_hashes(site)
    port = free_port()
    settings = {"DATABASE_PATH": str(site.file), "PUBLIC_ADDRESS": ADDRESS}
    with (
        running_server(tmp_path, port, tmp_path / "server.log", **settings),
        Client(
            base_url=f"http://127.0.0.1:{port}",
            headers={"Origin": ADDRESS},
            limits=Limits(max_connections=None),
            timeout=60,
        ) as browser,
        ThreadPoolExecutor(100) as people,
    ):
        waiting = [people.submit(sign_in, browser, ANNA, "x" * 16) for _ in range(100)]
        longest = 0.0
        asked = 0
        while not all(answer.done() for answer in waiting):
            start = time.perf_counter()
            assert browser.get("/health").status_code == 200
            longest = max(longest, time.perf_counter() - start)
            asked += 1
            time.sleep(0.02)
        for answer in waiting:
            assert_refused(answer.result(), "wrong_credentials")
        assert asked >= 10
        assert longest < 0.5
    # The largest amount that any program started by these tests has ever used, the server included.
    most = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    assert most / (1024**2 if sys.platform == "darwin" else 1024) < 300


@pytest.mark.parametrize("in_pieces", [False, True], ids=["known length", "in pieces"])
def test_a_large_request_is_refused(tmp_path, in_pieces):
    """docs/11, "Limits": a whole request has up to 100,000 bytes."""
    visitor = hotel_with_a_manager(tmp_path).visitor()
    body = {"email": ANNA, "password": PASSWORD, "something else": "x" * 100_000}
    content = json.dumps(body).encode()
    pieces = (content[start : start + 1000] for start in range(0, len(content), 1000))
    header = {"Content-Type": "application/json"}
    answer = visitor.post("/api/session", content=pieces if in_pieces else content, headers=header)
    assert_refused(answer, "invalid_input")


def test_a_large_request_is_refused_before_it_is_read(tmp_path):
    """This visitor announces 10 GB and sends nothing. A server that reads first would wait."""
    site = hotel_with_a_manager(tmp_path)
    port = free_port()
    settings = {"DATABASE_PATH": str(site.file), "PUBLIC_ADDRESS": ADDRESS}
    request = [
        "POST /api/session HTTP/1.1",
        "Host: hotel.example",
        f"Origin: {ADDRESS}",
        "Content-Type: application/json",
        "Content-Length: 10000000000",
        "\r\n",
    ]
    with (
        running_server(tmp_path, port, tmp_path / "server.log", **settings),
        socket.create_connection(("127.0.0.1", port), timeout=5) as connection,
    ):
        connection.sendall("\r\n".join(request).encode())
        answer = connection.recv(10_000).decode()
    assert answer.startswith("HTTP/1.1 422 ")


@pytest.mark.parametrize("table", ["users", "sessions"])
def test_a_failure_writes_no_values_into_the_log(tmp_path, capfd, table):
    """NFR-6: "... no log line contains announcement text, passwords, keys or request bodies."
    Usually the text of a database error contains all values that were sent to the database.
    """
    site = hotel_with_a_manager(tmp_path)
    site.now = datetime(2031, 5, 5, tzinfo=UTC)
    visitor = site.visitor()
    with site.engine.begin() as connection:
        connection.execute(text(f"ALTER TABLE {table} RENAME TO something_else"))
    capfd.readouterr()
    answer = sign_in(visitor, ANNA)
    assert_refused(answer, "unavailable")
    written = "".join(capfd.readouterr())
    assert "no such table" in written
    assert answer.json()["request_id"] in written
    for value in (ANNA, PASSWORD, site.password_hash, "2031-05-05"):
        assert value not in written
        assert value not in answer.text


def test_no_other_website_can_replace_the_cookie(tmp_path):
    """ADR-013. Browsers look at the beginning of the name. They accept such a cookie only together
    with the rules in test_the_cookie_is_protected.
    """
    cookie = cookie_of(sign_in(hotel_with_a_manager(tmp_path).visitor(), ANNA))
    assert cookie.key == "__Host-session"


def test_signing_out_removes_the_cookie(tmp_path):
    """Without "Secure" and the path, browsers ignore a change of this cookie (ADR-013)."""
    cookie = cookie_of(hotel_with_a_manager(tmp_path).signed_in(ANNA).delete("/api/session"))
    assert (cookie.key, cookie.value, cookie["max-age"]) == ("__Host-session", "", "0")
    assert cookie["secure"]
    assert cookie["path"] == "/"


def test_no_answer_can_be_shown_inside_another_website(tmp_path):
    """ADR-013. It is tested with the real server, because a refusal needs the header too."""
    site = Site(tmp_path)
    port = free_port()
    settings = {"DATABASE_PATH": str(site.file), "PUBLIC_ADDRESS": ADDRESS}
    with (
        running_server(tmp_path, port, tmp_path / "server.log", **settings),
        Client(base_url=f"http://127.0.0.1:{port}") as browser,
    ):
        for path, status in (("/health", 200), ("/api/session", 401), ("/calendar/unknown", 404)):
            answer = browser.get(path)
            assert answer.status_code == status
            assert answer.headers["Content-Security-Policy"] == "frame-ancestors 'none'"
